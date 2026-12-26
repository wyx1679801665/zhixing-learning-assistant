"""Public-web evidence retrieval with pinned DNS, bounded redirects and payloads."""
import http.client
import ipaddress
import json
import os
import socket
import ssl
import time
from datetime import datetime
from html.parser import HTMLParser
from urllib.parse import urlsplit,urljoin,urlunsplit
import httpx


def public_target(url):
    parsed=urlsplit(url)
    if parsed.scheme not in ('http','https') or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError('网址必须为无凭据的HTTP或HTTPS地址')
    if parsed.port not in (None,80 if parsed.scheme=='http' else 443):
        raise ValueError('只支持公共网页标准端口')
    addresses=socket.getaddrinfo(parsed.hostname,parsed.port or (443 if parsed.scheme=='https' else 80),type=socket.SOCK_STREAM)
    ips=[address[4][0] for address in addresses]
    if not ips or any(not ipaddress.ip_address(ip).is_global for ip in ips):
        raise ValueError('不允许访问本地、私有或特殊网络地址')
    return parsed,ips[0]


class PageText(HTMLParser):
    def __init__(self):
        super().__init__();self.hidden=0;self.title=False;self.titles=[];self.parts=[];self.published_at=None;self.math=[]

    @staticmethod
    def render_math(node):
        tag,children=node
        values=[PageText.render_math(child) if isinstance(child,tuple) else child for child in children]
        if tag=='msqrt':return '√('+''.join(values)+')'
        if tag=='msup' and len(values)>=2:return values[0]+'^'+values[1]
        if tag=='msub' and len(values)>=2:return values[0]+'_'+values[1]
        if tag=='mfrac' and len(values)>=2:return '('+values[0]+')/('+values[1]+')'
        return ''.join(values)

    def handle_starttag(self,tag,attrs):
        attributes=dict(attrs)
        if tag=='meta' and (attributes.get('property') or attributes.get('name') or attributes.get('itemprop') or '').lower() in ('article:published_time','datepublished','date'):
            try:self.published_at=datetime.fromisoformat((attributes.get('content') or '').replace('Z','+00:00')).isoformat()
            except ValueError:pass
        if tag in ('script','style','noscript','template'):self.hidden+=1
        if tag=='title':self.title=True
        if self.hidden:return
        # HTML permits a bare attribute (<img alt>), represented as None.
        if tag=='img' and (alt:=(attributes.get('alt') or '').strip()):self.parts.append(alt)
        if tag=='math':self.math=[('math',[])]
        elif self.math:self.math.append((tag,[]))

    def handle_endtag(self,tag):
        if tag in ('script','style','noscript','template'):self.hidden=max(0,self.hidden-1)
        if tag=='title':self.title=False
        if self.math and self.math[-1][0]==tag:
            node=self.math.pop()
            if self.math:self.math[-1][1].append(node)
            else:
                value=self.render_math(node).strip()
                if value:self.parts.append(value)

    def handle_data(self,data):
        if not self.hidden and data.strip():
            if self.math:
                self.math[-1][1].append(data.strip())
                return
            self.parts.append(data.strip())
            if self.title:self.titles.append(data.strip())


def fetch_page(url):
    for redirect in range(4):
        parsed,address=public_target(url)
        port=parsed.port or (443 if parsed.scheme=='https' else 80)
        connection=http.client.HTTPConnection(address,port,timeout=10)
        connection.connect()
        if parsed.scheme=='https':
            connection.sock=ssl.create_default_context().wrap_socket(connection.sock,server_hostname=parsed.hostname)
        try:
            target=urlunsplit(('', '',parsed.path or '/',parsed.query,''))
            connection.request('GET',target,headers={'Host':parsed.hostname,'User-Agent':'ZhixingCourseImporter/1.0','Accept-Encoding':'identity','Accept':'text/html,text/plain'})
            response=connection.getresponse()
            if response.status in (301,302,303,307,308):
                location=response.getheader('Location')
                if not location:raise ValueError('网页重定向缺少目标')
                url=urljoin(url,location)
                continue
            if response.status!=200:raise ValueError('网页不可访问，HTTP '+str(response.status))
            mime=response.getheader('Content-Type','').split(';')[0].strip().lower()
            if mime not in ('text/html','text/plain','application/xhtml+xml'):raise ValueError('当前仅支持网页和纯文本正文')
            if response.getheader('Content-Encoding','identity')!='identity':raise ValueError('不支持压缩网页响应')
            deadline=time.monotonic()+20
            parts=[];size=0
            while size<=2*1024*1024:
                if time.monotonic()>deadline:raise ValueError('网页读取超过时间限制')
                part=response.read1(65536)
                if not part:break
                parts.append(part);size+=len(part)
            data=b''.join(parts)
            if len(data)>2*1024*1024:raise ValueError('网页正文超过2MiB限制')
            charset=response.headers.get_content_charset() or 'utf-8'
            text=data.decode(charset,errors='replace')
            page=PageText()
            if mime=='text/plain':body=text;title=parsed.hostname
            else:
                page.feed(text);body='\n'.join(page.parts);title=' '.join(page.titles) or parsed.hostname
            if len(body.strip())<30:raise ValueError('网页没有足够正文，可能需要登录或动态加载')
            return {'url':url,'title':title[:300],'body':body,'domain':parsed.hostname,'published_at':page.published_at}
        finally:
            connection.close()
    raise ValueError('网页重定向次数超过限制')


from app.services import ai_runtime as rt

def search_status():
    provider=rt.get('search',os.getenv('ZHIXING_SEARCH_PROVIDER','tavily'))
    key_name='DASHSCOPE_API_KEY' if provider=='dashscope' else 'TAVILY_API_KEY'
    return {'provider':provider,'configured':rt.ready(key_name) and rt.get('mode')!='local' and provider in ('tavily','dashscope')}


class SearchProviderError(ValueError):
    def __init__(self, provider, status=None, missing_sources=False):
        self.provider=provider
        self.status=status
        self.missing_sources=missing_sources
        if missing_sources:
            message=f'{provider} 未返回可核对的搜索来源'
        elif status in (401,403):
            message=f'{provider} 拒绝访问（HTTP {status}），请检查密钥与联网搜索权限'
        elif status==429:
            message=f'{provider} 请求过多（HTTP 429）'
        else:
            message=f'{provider} 搜索返回 HTTP {status}'
        super().__init__(message)


def search_web(query, *, timeout=None):
    status=search_status()
    if not status['configured']:raise ValueError('实时搜索尚未配置，请联系管理员配置搜索服务')
    ticket=rt.reserve(status['provider'],'web-search')
    try:
        result=_search_web(query,timeout=timeout)
    except Exception:
        rt.finish(ticket)
        raise
    rt.finish(ticket,ok=True)
    return result

def _search_web(query, *, timeout=None):
    status=search_status()
    if not status['configured']:raise ValueError('实时搜索尚未配置，请联系管理员配置搜索服务')
    if timeout is None:
        default=90.0 if status['provider']=='dashscope' else 30.0
        try:timeout=float(os.getenv('ZHIXING_SEARCH_TIMEOUT_SECONDS',str(default)))
        except ValueError:timeout=default
        timeout=max(10.0,min(timeout,120.0))
    with httpx.Client(timeout=httpx.Timeout(timeout,connect=min(10.0,timeout)),follow_redirects=False,
            trust_env=os.getenv('ZHIXING_CLOUD_TRUST_ENV','0')=='1') as client:
        if status['provider']=='dashscope':
            response=client.post('https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation',
                headers={'Authorization':'Bearer '+rt.secret('DASHSCOPE_API_KEY')},
                json={'model':os.getenv('ZHIXING_SEARCH_MODEL','qwen-plus'),'input':{'messages':[{'role':'user','content':query}]},
                      'parameters':{'enable_search':True,'result_format':'message','search_options':{'forced_search':True,'enable_source':True}}})
            if response.status_code!=200:raise SearchProviderError(status['provider'],response.status_code)
            info=response.json().get('output',{}).get('search_info')
            if not isinstance(info,dict) or not isinstance(info.get('search_results'),list):raise SearchProviderError(status['provider'],missing_sources=True)
            raw=info['search_results']
        else:
            response=client.post('https://api.tavily.com/search',json={'api_key':rt.secret('TAVILY_API_KEY'),'query':query,'max_results':5,'search_depth':'basic','include_raw_content':False})
            if response.status_code!=200:raise SearchProviderError(status['provider'],response.status_code)
            raw=response.json().get('results')
    if not isinstance(raw,list):raise ValueError('搜索服务返回格式异常')
    candidates=[];seen=set()
    for item in raw[:5]:
        if not isinstance(item,dict):continue
        url=item.get('url','')
        if not isinstance(url,str):continue
        try:parsed,_=public_target(url)
        except (ValueError,OSError):continue
        canonical=urlunsplit((parsed.scheme,parsed.netloc,parsed.path.rstrip('/') or '/',parsed.query,''))
        if canonical in seen:continue
        seen.add(canonical)
        candidates.append({'url':canonical,'title':str(item.get('title',''))[:300],
                           'domain':parsed.hostname,'reason':str(item.get('content') or item.get('snippet') or '本次搜索返回的来源网址，正文需教师核实')[:1000],
                           'status':'unverified','published_at':None,'provider':status['provider']})
    return candidates


def search_failure_message(exc):
    """Keep provider/network failures distinct from a legitimate empty result."""
    status=search_status();provider=status['provider']
    if isinstance(exc,SearchProviderError):return str(exc)
    if isinstance(exc,httpx.TimeoutException):
        return f'{provider} 联网搜索超时；服务端已等待到配置上限，请稍后重试或切换搜索服务'
    if isinstance(exc,httpx.ConnectError):
        return f'{provider} 联网搜索连接失败；请检查本机网络、代理、DNS和防火墙'
    if isinstance(exc,httpx.HTTPError):
        return f'{provider} 联网搜索通信失败：{exc.__class__.__name__}'
    if isinstance(exc,ValueError):return str(exc)[:250]
    return f'{provider} 联网搜索失败：{exc.__class__.__name__}'



def search_course_platforms(query):
    import logging
    platforms=(('icourse163.org','中国大学MOOC'),('xuetangx.com','学堂在线'),
               ('higher.smartedu.cn','国家高等教育智慧教育平台'),('ocw.mit.edu','MIT OpenCourseWare'))
    from concurrent.futures import ThreadPoolExecutor

    def lookup(platform):
        domain,label=platform
        try:
            records=search_web('site:'+domain+' '+query,timeout=8.0)
        except (ValueError,OSError,httpx.HTTPError):
            logging.getLogger(__name__).info('Course search unavailable for %s',domain)
            return []
        return [{**item,'platform':label} for item in records
                if item['domain']==domain or item['domain'].endswith('.'+domain)][:2]

    with ThreadPoolExecutor(max_workers=len(platforms)) as executor:
        return [item for result in executor.map(lookup,platforms) for item in result]
