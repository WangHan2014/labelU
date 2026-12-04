from sqlalchemy.orm import Session

from labelu.internal.adapter.persistence import crud_sample
from labelu.internal.domain.models.sample import SampleState, TaskSample


def _seed_samples(db: Session, task_id: int = 310):
    specs = [
        (1, SampleState.DONE.value, 5),
        (2, SampleState.NEW.value, 0),
        (3, SampleState.SKIPPED.value, 0),
        (4, SampleState.NEW.value, 0),
        (5, SampleState.DONE.value, 2),
        (6, SampleState.NEW.value, 0),
    ]
    samples = [
        TaskSample(
            inner_id=inner_id,
            task_id=task_id,
            created_by=1,
            updated_by=1,
            data='{"result": "{}"}',
            state=state,
            annotated_count=count,
        )
        for inner_id, state, count in specs
    ]
    db.bulk_save_objects(samples, return_defaults=True)
    db.commit()
    return samples


def test_states_filter_returns_only_matching_states(db: Session):
    _seed_samples(db, task_id=310)

    results = crud_sample.list_by(
        db=db,
        task_id=310,
        after=None,
        before=None,
        page=0,
        size=100,
        sorting=None,
        states="NEW",
    )

    assert [s.inner_id for s in results] == [2, 4, 6]


def test_states_filter_supports_multiple_states(db: Session):
    _seed_samples(db, task_id=310)

    results = crud_sample.list_by(
        db=db,
        task_id=310,
        after=None,
        before=None,
        page=0,
        size=100,
        sorting=None,
        states="NEW,SKIPPED",
    )

    assert [s.inner_id for s in results] == [2, 3, 4, 6]


def test_states_filter_with_after_cursor_finds_next_new(db: Session):
    """Mirrors the frontend "next unannotated" query: first NEW sample after a cursor."""
    seeded = _seed_samples(db, task_id=310)
    id_of_first_new = seeded[1].id  # inner_id=2 is the first NEW sample
    expected_id = seeded[3].id  # inner_id=4 is the next NEW sample

    results = crud_sample.list_by(
        db=db,
        task_id=310,
        after=id_of_first_new,
        before=None,
        page=0,
        size=1,
        sorting=None,
        states="NEW",
    )

    assert len(results) == 1
    assert results[0].id == expected_id
    assert results[0].state == SampleState.NEW.value


def test_states_filter_combines_with_sorting(db: Session):
    _seed_samples(db, task_id=310)

    results = crud_sample.list_by(
        db=db,
        task_id=310,
        after=None,
        before=None,
        page=0,
        size=100,
        sorting="inner_id:desc",
        states="NEW",
    )

    assert [s.inner_id for s in results] == [6, 4, 2]


def test_states_filter_ignores_unknown_state_names(db: Session):
    _seed_samples(db, task_id=310)

    # fail-closed: unknown-only input matches no rows
    unknown_only = crud_sample.list_by(
        db=db,
        task_id=310,
        after=None,
        before=None,
        page=0,
        size=100,
        sorting=None,
        states="FOO",
    )
    assert unknown_only == []

    # mixed input keeps the valid part
    mixed = crud_sample.list_by(
        db=db,
        task_id=310,
        after=None,
        before=None,
        page=0,
        size=100,
        sorting=None,
        states="NEW,FOO",
    )
    assert [s.inner_id for s in mixed] == [2, 4, 6]


def test_no_states_filter_keeps_default_behavior(db: Session):
    _seed_samples(db, task_id=310)

    results = crud_sample.list_by(
        db=db,
        task_id=310,
        after=None,
        before=None,
        page=0,
        size=100,
        sorting=None,
    )

    assert [s.inner_id for s in results] == [1, 2, 3, 4, 5, 6]
