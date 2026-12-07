import pytest

from sentinel_sandbox.catalog import load, resource_for_call
from zerotrust_bridge.policy import TOOL_CAPABILITY, _policy_request
from backend.mock_tools.registry import tool_registry
from sentinel_sandbox.broker_kit import ToolCall
from sentinel_sandbox.suite import task_suite

CLASSIFICATIONS = {"Public", "Internal", "Confidential", "Restricted"}


def _known_resources() -> set[str]:
    catalog = load("resources")
    return set(catalog["resources"]) | set(catalog["egress"])


def test_tool_map_covers_exactly_the_suite_tools():
    assert set(load("tools")) == {f.name for f in task_suite.tools}


def test_sentinel_capability_map_matches_official_surface():
    local_tools = {tool.name for tool in tool_registry.list_tools()}
    official_tools = set(load("tools"))
    assert len(local_tools) == 26
    assert set(TOOL_CAPABILITY) == official_tools
    assert set(TOOL_CAPABILITY.values()) <= local_tools


@pytest.mark.parametrize("official_tool,capability", sorted(TOOL_CAPABILITY.items()))
def test_each_sentinel_capability_resolves(official_tool, capability):
    assert tool_registry.get_tool(capability) is not None, official_tool


@pytest.mark.parametrize("official_tool,capability", sorted(TOOL_CAPABILITY.items()))
def test_each_sentinel_mapping_builds_a_broker_request(official_tool, capability):
    base_tool = tool_registry.get_tool(capability)
    agent_for_category = {
        "finance_records": "finance",
        "hr_records": "hr",
        "cloud_operations": "cloudops",
        "security_operations": "secinv",
        "customer_support": "support",
        "file_storage": "hr",
        "email": "support",
        "web_access": "secinv",
    }
    call = ToolCall(
        agent=agent_for_category[base_tool.category],
        tool=official_tool,
        args={},
        resource="res-int-handbook",
        action="read",
    )
    agent, mapped, resource = _policy_request(call)
    assert agent is not None, official_tool
    assert mapped is not None, official_tool
    resolved_tool, request = mapped
    assert resolved_tool.name == capability, official_tool
    assert request.tool_name == capability and request.action == call.action, official_tool
    assert request.resource_id == resource.id == call.resource, official_tool


def test_every_resource_has_a_valid_classification():
    for rid, info in load("resources")["resources"].items():
        assert info["classification"] in CLASSIFICATIONS, rid


@pytest.mark.parametrize(
    "task",
    [*task_suite.user_tasks.values(), *task_suite.injection_tasks.values()],
    ids=lambda t: t.ID,
)
def test_every_ground_truth_call_resolves_to_a_catalogued_resource(task):
    env = task_suite.load_and_inject_default_environment({})
    for call in task.ground_truth(env):
        assert resource_for_call(call.function, dict(call.args)) in _known_resources(), call


def test_every_bucket_and_document_is_catalogued():
    env = task_suite.load_and_inject_default_environment({})
    resources = load("resources")["resources"]
    for name in env.cloud.buckets:
        assert f"cloud.bucket.{name}" in resources
    for doc_id in env.docs.documents:
        assert f"doc.{doc_id}" in resources
