import os
import random
import argparse
import signal
import time
from typing import Any
from celery import group, exceptions
from celery.canvas import Signature
from amqp import exceptions as amqpexceptions

from .task import invoice_create, user_create
from .app import user_account_create_queue_type

TASK_TIMEOUT = int(os.environ.get("TASK_TIMEOUT", "60"))
TASK_TIMEOUT_QUORUM = int(os.environ.get("TASK_TIMEOUT_QUORUM", "600"))

def gen_load(num_tasks: int, sleep_duration: float, quiet: bool, quorum: bool, 
             randomize: bool = True, wait_for_result: bool = False):
    if not quiet:
        if quorum:
            print("Sending tasks to quorum queue.")
        else:
            print(f"Sending tasks to {user_account_create_queue_type} queue.")

    signatures: list[Signature] = []
    for i in range(num_tasks):
        if randomize:
            sleep_duration_task = sleep_duration * 2 * random.random() 
        else:
            sleep_duration_task = sleep_duration

        if quorum:
            signatures.append(invoice_create.s(i, sleep_duration_task))
        else:
            signatures.append(user_create.s(i, sleep_duration_task))

    if wait_for_result:
        if quorum:
            task_timeout = TASK_TIMEOUT_QUORUM
        else:
            task_timeout = TASK_TIMEOUT
        start = time.time()
        start_timeout = time.time()
        res = group(signatures).apply_async()
        end_send = time.time()
        print(f"Finished sending tasks after {end_send - start:.3f}s")
        arrived = {}
        def record_task_id(task_id, value):
            arrived[task_id] = value
        try:
            # Using join() instead of join_native() or get() is important at
            # this point. Gathering tasks with join_native() will use a pub/sub
            # mechanism. This can cause finished tasks to be missed sometimes.
            # Using get() would fallback to join_native(), since the valkey
            # backend supports it. Hence, it is necessary to explicitly use
            # join(), which polls for results.
            res.join(timeout=task_timeout, propagate=True, callback=record_task_id)
        except exceptions.TimeoutError:
            end_timeout = time.time()
            print(f"Timeout after {end_timeout - start_timeout:.3f}s. Tasks not finished.")
            all_ids = [task.id for task in res.results]
            missing = [task_id for task_id in all_ids if task_id not in arrived]
            print(f"Total results = {len(all_ids)}, missing results = {len(missing)}")
            print(f"Successful tasks (max 5):")
            for tid in all_ids[:5]:
                print(f"Successful task_id = {tid}")
            print(f"Missing tasks (max 5):")
            for tid in missing[:5]:
                print(f"Missing tid = {tid}")
            exit(1)
        except amqpexceptions.ConnectionForced:
            end_timeout = time.time()
            print(f"Broker forced connection closure after {end_timeout - start_timeout:.3f}s. Tasks not finished.")
            exit(1)
        except amqpexceptions.ConsumerCancelled:
            end_timeout = time.time()
            print(f"Received consumer cancel notification after {end_timeout - start_timeout:.3f}s. Tasks not finished.")
            exit(1)
        end = time.time()
        print(f"All tasks finished in {end - start:.3f}s")
    else:
        res = group(signatures).apply_async()
        print("All tasks sent.")

repeat = True
def stop_handler(signum: Any, frame: Any) -> None:
    global repeat
    repeat = False

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate demo tasks that need a fixed amount of time to be processed")
    parser.add_argument("num_tasks", help="The number of tasks to generate", type=int)
    parser.add_argument("sleep", help="The average duration in seconds to sleep. Will sleep between zero and twice the given duration.", type=float)
    parser.add_argument("--quiet", help="Do not print output", action="store_true")
    parser.add_argument("--quorum", help="Use quorum queues. Default is classic queues", action="store_true")
    parser.add_argument("--random", help="Set a random sleep time instead if a fixed sleep time", action="store_true")
    parser.add_argument("--seed", help="The random seed to use", type=int, default=10)

    fixed_repeat_group = parser.add_mutually_exclusive_group()
    fixed_repeat_group.add_argument("--time", help="Measure the time taken to execute all tasks", action="store_true")
    fixed_repeat_group.add_argument("--repeat-after",
                        help="Send the same kind of tasks again after the given number of seconds.", type=float,
                        default=0)

    args = parser.parse_args()

    global repeat
    num_tasks: int = args.num_tasks
    sleep_duration: float = args.sleep
    repeat_after: float = args.repeat_after
    quiet: bool = args.quiet
    quorum: bool = args.quorum
    random_sleep_duration: bool = args.random
    timeit: bool = args.time
    random.seed(args.seed)
    if repeat_after:
        signal.signal(signal.SIGTERM, stop_handler)
        signal.signal(signal.SIGINT, stop_handler)
        while(repeat):
            gen_load(num_tasks, sleep_duration, quiet, quorum, random_sleep_duration, False)
            time.sleep(repeat_after)
        print("Stopped sending tasks")
    elif timeit:
        gen_load(num_tasks, sleep_duration, quiet, quorum, random_sleep_duration, True)
    else:
        gen_load(num_tasks, sleep_duration, quiet, quorum, random_sleep_duration, False)
