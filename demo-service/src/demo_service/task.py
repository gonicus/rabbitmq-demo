import time
from .app import app
from celery import shared_task

@shared_task(queue="user.account.create.demo-service")
def user_create(id: str, sleep_duration: int):
    time.sleep(sleep_duration)
    return f"Finished task={id}"

@shared_task(queue="payment.invoice.create.demo-service")
def invoice_create(id: str, sleep_duration: int):
    time.sleep(sleep_duration)
    return f"Finished task={id}"

