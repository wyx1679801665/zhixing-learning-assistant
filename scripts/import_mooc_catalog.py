"""Optional offline Windows import for the installed 1.2.2 edition."""
from pathlib import Path
import getpass
import os
import sys


def main(root, base):
    root, base = root.resolve(), base.resolve()
    if not (root / 'scripts/ZhixingAI.marker').is_file():
        raise SystemExit('未找到知行安装目录')
    if not base.is_dir() or (base.parent / 'data-operations/next.json').exists():
        raise SystemExit('请先初始化知行，完成可能待处理的恢复操作并退出服务。')
    os.environ['ZHIXING_DATA'] = str(base)
    sys.path[:0] = [str(root / 'scripts'), str(root / 'backend')]
    from instance import select_instance
    lock, _ = select_instance(True)
    if not (Path(os.environ['ZHIXING_DATA']) / 'zhixing.db').is_file():
        raise SystemExit('尚未初始化知行数据。')
    os.chdir(root)
    from app.main import app
    from app.services import public_catalog
    from fastapi.testclient import TestClient
    public_catalog.ROOT = Path(__file__).resolve().parents[1]
    courses, sources = public_catalog.load_catalog()
    print(f'导入 {len(courses)} 门候选课程及 {len(sources)} 条全校可见的公开资料导读。不会发布授课班级或导入试题。')
    if input('请先做好备份，确认导入请输入 YES：').strip() != 'YES':
        return
    client = TestClient(app)
    result = client.post('/api/v1/auth/login', json={
        'username':input('管理员账号：').strip(), 'password':getpass.getpass('管理员密码：')
    })
    if not result.is_success:
        raise SystemExit('登录失败，请在知行确认账号状态。')
    try:
        if result.json()['role'] != 'admin' or result.json()['must_change']:
            raise SystemExit('请使用已完成首次登录的管理员账号。')
        stats = public_catalog.import_catalog()
        print('导入完成。新增导读', stats['created_sources'], '已存在', stats['skipped_sources'])
    finally:
        client.post('/api/v1/auth/logout')
        client.close()
        lock.close()


if __name__ == '__main__':
    main(Path(sys.executable).parents[1], Path(os.environ['LOCALAPPDATA']) / 'Zhixing/ZhixingAI/data')
