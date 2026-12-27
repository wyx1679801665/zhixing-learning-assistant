from app.services.course_links import course_links


def test_mooc_course_mapping():
    groups = course_links()
    assert set(groups) == {'project-python-foundations'} | {f'public-C{i:02d}' for i in range(1, 37)}
    links = [item for group in groups.values() for item in group]
    assert len(links) == len({(item['course_id'], item['url']) for item in links}) == 40
    assert all(item['url'].startswith('https://www.icourse163.org/course/') for item in links)
    assert groups['public-C01'][0]['checked_at'] == '2026-11-15'
    assert groups['project-python-foundations'][0]['checked_at'] == '2026-12-26'
