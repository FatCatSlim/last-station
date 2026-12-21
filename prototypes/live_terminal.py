import threading

cycle = 0
stop_event = threading.Event()


def automatic_cycle():
    global cycle
    while not stop_event.wait(5):
        cycle += 1
        print(f"Current cycle: {cycle}")


cycle_thread = threading.Thread(target=automatic_cycle)
cycle_thread.start()
try:
    while True:
        user_input = input("Enter command (q to quit): ")
        if user_input.lower() == "q":
            break

except KeyboardInterrupt:
    print("Exiting...")

finally:
    stop_event.set()
    cycle_thread.join()
