from .models import Employee


def employee_account(request):
    employee_id = request.session.get("employee_id")
    employee = None

    if employee_id:
        employee = (
            Employee.objects
            .select_related("role")
            .filter(id=employee_id)
            .first()
        )

    return {"employee_account": employee}