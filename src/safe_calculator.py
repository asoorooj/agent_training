import ast
import operator
from pydantic import BaseModel, Field

# 1 Sandboxed Tool Suite Formulation
class CalculatorInput(BaseModel):
    expression: str = Field(
        ...,
        description="A strictly mathematical expression string to evaluate (e.g. '17 * 4 + 23'). Letters or statements forbidden."
    )

def safe_calculator(expression: str) -> float:
    ALLOWED_OPERATORS = {
        ast.Add: operator.add,      # +
        ast.Sub: operator.sub,      # -
        ast.Mult: operator.mul,    # *
        ast.Div: operator.truediv, # /
        ast.FloorDiv: operator.floordiv, # //
        ast.Mod: operator.mod,     # %
        ast.Pow: operator.pow,     # **
        ast.USub: operator.neg,    # unary - (e.g. -5)
        ast.UAdd: operator.pos,    # unary + (e.g. +5)
    }
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as e:
        raise ValueError(f"Invalid mathematical syntax: {e}")

    def _eval(node):
        # 1. Numbers (int, float)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value

        # 2. Binary operations (e.g., 17 * 4)
        if isinstance(node, ast.BinOp) and type(node.op) in ALLOWED_OPERATORS:
            left = _eval(node.left)
            right = _eval(node.right)
            # Optional: guard against massive exponents like 9**9**9
            if isinstance(node.op, ast.Pow) and right > 1000:
                raise ValueError("Exponent too large")
            return ALLOWED_OPERATORS[type(node.op)](left, right)

        # 3. Unary operations (e.g., -23)
        if isinstance(node, ast.UnaryOp) and type(node.op) in ALLOWED_OPERATORS:
            return ALLOWED_OPERATORS[type(node.op)](_eval(node.operand))

        # Reject everything else (Names/letters, Calls, Attributes, Lists, etc.)
        raise ValueError(f"Disallowed expression element: {type(node).__name__}")

    val = _eval(tree.body)

    return val

