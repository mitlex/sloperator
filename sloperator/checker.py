from sloperator.errors import SlopSyntaxError
from sloperator.parser.ast import (
    Assign,
    Binary,
    Block,
    Call,
    Expr,
    ExprStmt,
    FunctionDecl,
    Grouping,
    If,
    Literal,
    Logical,
    Program,
    Ship,
    Stmt,
    Unary,
    VarDecl,
    Variable,
    While,
)


def check(program: Program) -> None:
    Checker().check_statements(program)


class Checker:
    def __init__(self) -> None:
        self.scopes: list[dict[str, bool]] = [{}]

    def check_statements(self, statements: tuple[Stmt, ...] | Program) -> None:
        for statement in statements:
            self.check_statement(statement)

    def check_statement(self, statement: Stmt) -> None:
        match statement:
            case VarDecl(name, initializer, mutable):
                if not mutable:
                    self.check_constant_expression(initializer)
                self.declare(name.lexeme, not mutable)
            case Block(statements):
                self.check_block(statements)
            case If(_, then_branch, else_branch):
                self.check_block(then_branch.statements)
                if else_branch is not None:
                    self.check_block(else_branch.statements)
            case While(_, body):
                self.check_block(body.statements)
            case FunctionDecl(name, params, body):
                self.declare(name.lexeme, False)
                self.push_scope()
                for param in params:
                    self.declare(param.lexeme, False)
                self.check_statements(body.statements)
                self.pop_scope()
            case Assign() | ExprStmt() | Ship():
                return
            case _:
                raise NotImplementedError(f"unknown statement {statement!r}")

    def check_block(self, statements: tuple[Stmt, ...]) -> None:
        self.push_scope()
        try:
            self.check_statements(statements)
        finally:
            self.pop_scope()

    def check_constant_expression(self, expression: Expr) -> None:
        match expression:
            case Literal():
                return
            case Variable(name):
                if not self.is_constant(name.lexeme):
                    raise SlopSyntaxError(
                        name.line,
                        "loadbearing initializer can only reference earlier "
                        f"loadbearing names, found '{name.lexeme}'",
                    )
            case Grouping(inner):
                self.check_constant_expression(inner)
            case Unary(_, operand):
                self.check_constant_expression(operand)
            case Binary(left, _, right) | Logical(left, _, right):
                self.check_constant_expression(left)
                self.check_constant_expression(right)
            case Call():
                raise SlopSyntaxError(
                    expression.line,
                    "function calls are not allowed in a loadbearing initializer",
                )
            case _:
                raise NotImplementedError(f"unknown expression {expression!r}")

    def declare(self, name: str, is_constant: bool) -> None:
        scope = self.scopes[-1]
        if name not in scope:
            scope[name] = is_constant

    def is_constant(self, name: str) -> bool:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return False

    def push_scope(self) -> None:
        self.scopes.append({})

    def pop_scope(self) -> None:
        self.scopes.pop()
