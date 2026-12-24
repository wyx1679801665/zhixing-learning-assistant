"""Allocate immutable display numbers for a goal's planning runs."""
from app.core.db import one,run


def next_run_number(db,goal_id):
    number=one(db,'SELECT next_planning_run_number AS n FROM goals WHERE id=:g',g=goal_id)['n']
    run(db,'UPDATE goals SET next_planning_run_number=next_planning_run_number+1 WHERE id=:g',g=goal_id)
    return number
