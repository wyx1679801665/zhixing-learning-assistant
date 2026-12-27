from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from app.core.db import transaction,run
from app.services.learning import allocate

def test_comfortable_schedule_preserves_work_with_reasonable_days(clients):
    today=datetime.now(ZoneInfo('Asia/Shanghai')).date()
    with transaction() as db:
        run(db,"UPDATE budgets SET daily_minutes=120,weekly_minutes=300,days='[0,1,2,3,4,5,6]' WHERE user_id='student'")
        schedule=allocate(db,'student',300,(today+timedelta(days=20)).isoformat(),goal_limit=300,pace='comfortable')
    assert sum(day['minutes'] for day in schedule)==300
    assert max(day['minutes'] for day in schedule)<=45
    assert all(day['minutes']>=30 for day in schedule)
    assert [day['date'] for day in schedule]==sorted(day['date'] for day in schedule)

def test_tight_deadline_uses_available_budget_without_dropping_work(clients):
    today=datetime.now(ZoneInfo('Asia/Shanghai')).date()
    with transaction() as db:
        run(db,"UPDATE budgets SET daily_minutes=120,weekly_minutes=600,days='[0,1,2,3,4,5,6]' WHERE user_id='student'")
        schedule=allocate(db,'student',100,today.isoformat(),goal_limit=300,pace='comfortable')
    assert schedule==[{'date':today.isoformat(),'minutes':100}]

def test_topic_boundaries_produce_natural_session_lengths(clients):
    today=datetime.now(ZoneInfo('Asia/Shanghai')).date()
    with transaction() as db:
        run(db,"UPDATE budgets SET daily_minutes=120,weekly_minutes=600,days='[0,1,2,3,4,5,6]' WHERE user_id='student'")
        schedule=allocate(db,'student',233,(today+timedelta(days=60)).isoformat(),goal_limit=300,pace='topic',topic_minutes=[118,80,35])
    assert [day['minutes'] for day in schedule]==[40,39,39,40,40,35]
    assert sum(day['minutes'] for day in schedule)==233

def test_topic_split_respects_short_daily_budget(clients):
    today=datetime.now(ZoneInfo('Asia/Shanghai')).date()
    with transaction() as db:
        run(db,"UPDATE budgets SET daily_minutes=45,weekly_minutes=225 WHERE user_id='student'")
        schedule=allocate(db,'student',128,(today+timedelta(days=10)).isoformat(),goal_limit=300,pace='topic',topic_minutes=[32,48,48])
    assert [day['minutes'] for day in schedule]==[32,24,24,24,24]
