import threading
import msvcrt

cycle = 0
stop_event = threading.Event()


def automatic_cycle():
    global cycle
    while not stop_event.wait(5):
        cycle += 1


def render_input(input_buffer):
    print("\r\033[2K", end="")
    print(f"Operator input: {input_buffer}", end="", flush=True)


cycle_thread = threading.Thread(target=automatic_cycle)
cycle_thread.start()
input_buffer = ""
last_displayed_cycle = 0
try:
    render_input(input_buffer)
    while True:
        if msvcrt.kbhit():
            char = msvcrt.getwch()
            if char.isprintable():
                input_buffer += char
                render_input(input_buffer)
            elif char == "\b":
                input_buffer = input_buffer[:-1]
                render_input(input_buffer)
            elif char == "\r":
                if input_buffer.lower() == "q":
                    break
                else:
                    print(f"\nInput received: {input_buffer}")
                    input_buffer = ""
                    render_input(input_buffer)

        current_cycle = cycle
        if last_displayed_cycle != current_cycle:
            print("\r\033[2K", end="")
            print(f"Current cycle: {current_cycle}")
            render_input(input_buffer)
            last_displayed_cycle = current_cycle
        stop_event.wait(0.05)

except KeyboardInterrupt:
    print("Exiting...")

finally:
    stop_event.set()
    cycle_thread.join()
