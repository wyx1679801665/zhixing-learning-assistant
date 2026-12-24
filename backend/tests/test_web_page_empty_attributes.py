import pytest
from app.services.web_evidence import PageText


@pytest.mark.parametrize('image',[
    '<img alt>','<img alt="">','<img>','<img alt="   ">',
    '<img alt="说明" alt>',
])
def test_empty_image_attribute_preserves_surrounding_teaching_text(image):
    page=PageText()
    page.feed('<title>需求建模</title><p>访谈需要确认参与者目标。</p>'+image+'<p>用例记录参与者与系统交互。</p>')
    page.close()
    assert page.titles==['需求建模']
    assert page.parts==['需求建模','访谈需要确认参与者目标。','用例记录参与者与系统交互。']


def test_valid_alt_is_preserved_and_hidden_text_is_not_imported():
    page=PageText()
    page.feed('<script><img alt></script><template><img alt="隐藏文字"></template><p>设计阶段</p><img alt=" 接口契约示意图 "><p>明确数据格式。</p>')
    page.close()
    assert page.parts==['设计阶段','接口契约示意图','明确数据格式。']


def test_bare_metadata_attributes_do_not_break_body_extraction():
    page=PageText()
    page.feed('<meta property><meta name="date" content><p>需求阶段形成需求说明。</p><img alt>')
    page.close()
    assert page.published_at is None
    assert page.parts==['需求阶段形成需求说明。']
