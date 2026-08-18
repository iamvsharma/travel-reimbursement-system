from app.domain.models.employee import EmployeeModel
from app.domain.schemas.employee import Employee


def employee_model_to_schema(
    model: EmployeeModel,
) -> Employee:
    """
    Convert SQLAlchemy EmployeeModel into
    the Pydantic domain Employee schema.
    """

    return Employee.model_validate(
        model,
        from_attributes=True,
    )