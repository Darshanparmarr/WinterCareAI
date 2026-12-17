from fastapi import APIRouter

from app.api.deps import AdminUser, DbSession, VolunteerUser
from app.models.enums import DistributionStatus
from app.schemas.matching import AssignVolunteerBody, DeclineBody, DistributionOut, TaskOut, VolunteerOption
from app.services import fulfilment as service

router = APIRouter(tags=["distribution"])


@router.get("/distributions", response_model=list[DistributionOut])
def list_distributions(db: DbSession, _admin: AdminUser, status: DistributionStatus | None = None):
    """Every approved allocation, newest first, with pickup, destination and volunteer."""
    return service.list_distributions(db, status)


@router.get("/distributions/volunteers", response_model=list[VolunteerOption])
def list_volunteers(db: DbSession, _admin: AdminUser):
    """Active volunteers and their current workload."""
    return service.list_volunteers(db)


@router.post("/distributions/{distribution_id}/assign", response_model=DistributionOut)
def assign(distribution_id: int, body: AssignVolunteerBody, db: DbSession, admin: AdminUser):
    return service.assign_volunteer(db, admin, distribution_id, body.volunteer_id)


@router.post("/distributions/{distribution_id}/cancel", response_model=DistributionOut)
def cancel(distribution_id: int, db: DbSession, admin: AdminUser):
    """Cancel an allocation before pickup; the stock returns to inventory."""
    return service.cancel_distribution(db, admin, distribution_id)


@router.get("/tasks", response_model=list[TaskOut])
def list_tasks(db: DbSession, volunteer: VolunteerUser):
    """The signed-in volunteer's tasks, newest first (also their activity history)."""
    return service.list_tasks(db, volunteer)


@router.post("/tasks/{task_id}/accept", response_model=TaskOut)
def accept(task_id: int, db: DbSession, volunteer: VolunteerUser):
    return service.accept_task(db, volunteer, task_id)


@router.post("/tasks/{task_id}/decline", response_model=TaskOut)
def decline(task_id: int, db: DbSession, volunteer: VolunteerUser, body: DeclineBody | None = None):
    return service.decline_task(db, volunteer, task_id, body.reason if body else None)


@router.post("/tasks/{task_id}/pickup", response_model=TaskOut)
def pickup(task_id: int, db: DbSession, volunteer: VolunteerUser):
    """Items collected from the donor: the allocation is now in transit."""
    return service.pickup_task(db, volunteer, task_id)


@router.post("/tasks/{task_id}/deliver", response_model=TaskOut)
def deliver(task_id: int, db: DbSession, volunteer: VolunteerUser):
    """Items handed to the organization: fulfilment and inventory are updated."""
    return service.deliver_task(db, volunteer, task_id)
