import os
from celery import Celery
from kombu import Queue, Exchange

REQUIRE_QUORUM_QEUEUS = os.getenv("REQUIRE_QUORUM_QEUEUS", "false").strip().lower() in {"true"}
if REQUIRE_QUORUM_QEUEUS:
    user_account_create_queue_type = "quorum"
else:
    user_account_create_queue_type = "classic"

app = Celery("task", 
             broker=os.environ.get("BROKER_URL", "amqp://admin:admin@rabbitmq:5672"),
             result_backend=os.environ.get("RESULT_BACKEND", "rpc://"),
             worker_cancel_long_running_tasks_on_connection_loss=True)
users_exchange = Exchange("user.commands", type="topic")
payments_exchange = Exchange("payment.commands", type="topic")

app.conf.task_queues = (
    Queue("user.account.create.demo-service", exchange=users_exchange, routing_key="user.account.create",
          queue_arguments={"x-queue-type": user_account_create_queue_type}),
    Queue("payment.invoice.create.demo-service", exchange=payments_exchange, routing_key="payment.invoice.create",
          queue_arguments={"x-queue-type": "quorum"}),
)

# Let the result backend cache for 10 minutes.
app.conf.result_expires = 600
app.conf.redis_socket_timeout = 0.5
app.conf.redis_retry_on_timeout = True
app.conf.task_reject_on_worker_lost = True
app.conf.broker_transport_options = {'confirm_publish': True}
app.conf.broker_connection_max_retries = None
app.conf.broker_channel_error_retry = None
app.conf.task_publish_retry_policy = {
    'max_retries': None,
    'interval_start': 0,
    'interval_step': 0.2,
    'interval_max': 0.2,
    'retry_errors': None,
}

app.autodiscover_tasks()
