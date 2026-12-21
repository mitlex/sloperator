from sloperator.lexer import TokenType, tokenize
from sloperator.parser import parse
from sloperator.parser.ast import Binary, ExprStmt, Literal
from sloperator.runner import run_source


def test_multiplication_binds_tighter_than_addition():
    (statement,) = parse(tokenize("2 + 3 * 4✨"))
    assert isinstance(statement, ExprStmt)
    expr = statement.expression
    assert isinstance(expr, Binary) and expr.operator.type is TokenType.PLUS
    assert isinstance(expr.left, Literal) and expr.left.value == 2
    assert isinstance(expr.right, Binary) and expr.right.operator.type is TokenType.STAR

    result = run_source("hallucinate(2 + 3 * 4)✨")
    assert result.stderr == ""
    assert result.stdout == "14\n"
