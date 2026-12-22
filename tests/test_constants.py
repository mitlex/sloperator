import pytest

from sloperator.runner import run_source


def run(source: str) -> str:
    result = run_source(source)
    assert result.stderr == "", result.stderr
    assert result.exit_code == 0
    return result.stdout


def fails(source: str) -> str:
    result = run_source(source)
    assert result.exit_code == 1
    return result.stderr.rstrip("\n")


def test_constant_initializers_support_operators_and_earlier_constants():
    source = """loadbearing A = (1 + 2) * 3 - 4 / 2✨
loadbearing B = A > 0 && ✅✨
loadbearing C = “a” + “b”✨
hallucinate(A)✨
hallucinate(B)✨
hallucinate(C)✨"""
    assert run(source) == "7\n✅\nab\n"


def test_constants_work_in_blocks_and_functions_and_can_shadow():
    source = """loadbearing OUTER = 2✨
{
    loadbearing OUTER = OUTER + 1✨
    hallucinate(OUTER)✨
}
slop mutable = 1✨
{
    loadbearing mutable = 2✨
    hallucinate(mutable)✨
}
hallucinate(mutable)✨
clanker compute() {
    loadbearing RESULT = OUTER * 5✨
    ship RESULT✨
}
hallucinate(compute())✨"""
    assert run(source) == "3\n2\n1\n10\n"


def test_inner_slop_can_shadow_an_outer_constant_and_be_assigned():
    source = """loadbearing X = 1✨
{
    slop X = 2✨
    X = 3✨
    hallucinate(X)✨
}
hallucinate(X)✨"""
    assert run(source) == "3\n1\n"


def test_reassignment_reports_loadbearing_specific_error():
    source = """loadbearing MAX = 3✨
MAX = 4✨"""
    assert fails(source) == ("SlopLang runtime error at line 2: cannot assign to loadbearing 'MAX'")


def test_reassignment_is_checked_only_when_executed():
    source = """loadbearing X = 1✨
vibe ❌ {
    X = 2✨
}
hallucinate(X)✨"""
    assert run(source) == "1\n"


@pytest.mark.parametrize(
    ("source", "line"),
    [
        ("loadbearing x = 1✨\nloadbearing x = 2✨", 2),
        ("loadbearing x = 1✨\nslop x = 2✨", 2),
        ("slop x = 1✨\nloadbearing x = 2✨", 2),
        ("clanker x() {\n}\nloadbearing x = 1✨", 3),
        ("loadbearing x = 1✨\nclanker x() {\n}", 2),
        ("clanker f(x) {\n    loadbearing x = 1✨\n}\nf(0)✨", 2),
    ],
)
def test_same_scope_redeclaration_is_rejected(source: str, line: int):
    assert fails(source) == (
        f"SlopLang runtime error at line {line}: 'x' is already declared in this scope"
    )


@pytest.mark.parametrize(
    ("source", "line", "message"),
    [
        (
            "slop count = 1✨\nloadbearing MAX = count✨",
            2,
            "loadbearing initializer can only reference earlier loadbearing names, found 'count'",
        ),
        (
            "clanker f(count) {\n    loadbearing MAX = count✨\n}",
            2,
            "loadbearing initializer can only reference earlier loadbearing names, found 'count'",
        ),
        (
            "clanker add(a, b) {\n    ship a + b✨\n}\nloadbearing F = add✨",
            4,
            "loadbearing initializer can only reference earlier loadbearing names, found 'add'",
        ),
        (
            "loadbearing P = hallucinate✨",
            1,
            "loadbearing initializer can only reference earlier loadbearing names, "
            "found 'hallucinate'",
        ),
        (
            "clanker add(a, b) {\n    ship a + b✨\n}\nloadbearing X = add(1, 2)✨",
            4,
            "function calls are not allowed in a loadbearing initializer",
        ),
        (
            "loadbearing X = X + 1✨",
            1,
            "loadbearing initializer can only reference earlier loadbearing names, found 'X'",
        ),
        (
            "loadbearing A = B✨\nloadbearing B = 1✨",
            1,
            "loadbearing initializer can only reference earlier loadbearing names, found 'B'",
        ),
        (
            "clanker f() {\n    loadbearing Y = X✨\n}\nloadbearing X = 1✨",
            2,
            "loadbearing initializer can only reference earlier loadbearing names, found 'X'",
        ),
        (
            "loadbearing X = 1✨\n{\n    slop X = 2✨\n    loadbearing Y = X✨\n}",
            4,
            "loadbearing initializer can only reference earlier loadbearing names, found 'X'",
        ),
        (
            "loadbearing X = 1✨\nclanker f(X) {\n    loadbearing Y = X✨\n}",
            3,
            "loadbearing initializer can only reference earlier loadbearing names, found 'X'",
        ),
        (
            "clanker f() {\n    slop X = 1✨\n    loadbearing Y = X✨\n}",
            3,
            "loadbearing initializer can only reference earlier loadbearing names, found 'X'",
        ),
    ],
)
def test_invalid_constant_initializers_are_rejected_statically(
    source: str, line: int, message: str
):
    result = run_source(source)
    assert result.stdout == ""
    assert result.stderr == f"SlopLang syntax error at line {line}: {message}\n"
    assert result.exit_code == 1


def test_static_validation_runs_before_any_output_in_untaken_branches():
    source = """hallucinate(“before”)✨
vibe ❌ {
    slop count = 1✨
    loadbearing X = count✨
}"""
    result = run_source(source)
    assert result.stdout == ""
    assert result.stderr == (
        "SlopLang syntax error at line 4: loadbearing initializer can only reference "
        "earlier loadbearing names, found 'count'\n"
    )
    assert result.exit_code == 1
