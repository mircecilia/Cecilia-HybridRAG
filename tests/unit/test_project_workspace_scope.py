from ui.project_workspace import (
    code_research_status_label,
    reconcile_scope_selection,
    toggle_project_research_drawer_state,
)


def test_reconcile_scope_selection_defaults_to_all_docs():
    selected, known = reconcile_scope_selection(
        all_uids=["d1", "d2", "d3"],
        persisted_selected=None,
        known_uids=None,
    )
    assert selected == ["d1", "d2", "d3"]
    assert known == ["d1", "d2", "d3"]


def test_reconcile_scope_selection_auto_includes_new_docs_when_previously_full():
    selected, known = reconcile_scope_selection(
        all_uids=["d1", "d2", "d3"],
        persisted_selected=["d1", "d2"],
        known_uids=["d1", "d2"],
    )
    assert selected == ["d1", "d2", "d3"]
    assert known == ["d1", "d2", "d3"]


def test_reconcile_scope_selection_keeps_custom_subset_on_new_docs():
    selected, known = reconcile_scope_selection(
        all_uids=["d1", "d2", "d3"],
        persisted_selected=["d1"],
        known_uids=["d1", "d2"],
    )
    assert selected == ["d1"]
    assert known == ["d1", "d2", "d3"]


def test_reconcile_scope_selection_prunes_removed_docs():
    selected, known = reconcile_scope_selection(
        all_uids=["d1", "d3"],
        persisted_selected=["d1", "d2"],
        known_uids=["d1", "d2", "d3"],
    )
    assert selected == ["d1"]
    assert known == ["d1", "d3"]


def test_toggle_project_research_drawer_allows_one_open_project():
    state: dict[str, object] = {}

    assert toggle_project_research_drawer_state(state, "p1") == "p1"
    assert state["agent_project_research_drawer_open_uid"] == "p1"
    assert toggle_project_research_drawer_state(state, "p2") == "p2"
    assert state["agent_project_research_drawer_open_uid"] == "p2"
    assert toggle_project_research_drawer_state(state, "p2") == ""


def test_code_research_status_label_maps_known_statuses():
    assert code_research_status_label("idle") == "未开始"
    assert code_research_status_label("running") == "进行中"
    assert code_research_status_label("completed") == "已完成"
    assert code_research_status_label("failed") == "失败"
    assert code_research_status_label("unknown") == "未开始"
