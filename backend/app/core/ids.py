from uuid import uuid4

def generate_claim_id() -> str:
    """
    Generate a unique claim identifier

    Returns:
        str: unique id for claim
    """
    return f"CLM_{uuid4().hex}"

def generate_expense_id() -> str:
    return f"EXP_{uuid4().hex}"

def generate_receipt_id() -> str:
    return f"RECEIPT_{uuid4().hex}"