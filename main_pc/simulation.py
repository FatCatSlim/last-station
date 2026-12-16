import time
import os
import math

if os.name == "nt":
    import msvcrt  # Windows module for keyboard input detection
else:
    msvcrt = None

import subprocess  # Run external commands, e.g., clearing the screen
import textwrap  # Format text output, e.g., wrapping long messages

from agent_runner import build_adviser_input, run_adviser
from cache import (
    add_cycle_report,
    get_recent_cycle_history,
    load_resources,
    save_resources,
)
from config import STATION_NAME
from tools import (
    advance_cycle,
    check_hub_health,
    dispatch_expedition,
    get_engineering,
    get_expedition,
    get_hub_info,
    get_infrastructure,
    get_resources,
    request_farm_breaker_repair,
    request_generator_repair,
    request_pump_repair,
)

# Seconds interval between automatic cycles
AUTO_CYCLE_INTERVAL = 10  # seconds between cycles
AUTO_REPORT_DURATION = 3  # how long the report is displayed

# Power thresholds warning levels
MAINTENANCE_POWER_THRESHOLD = 60  # maintenance is required
DEGRADED_POWER_THRESHOLD = 50  # -20% production at this point
CRITICAL_POWER_THRESHOLD = 20  #  power is critical
STANDBY_POWER_THRESHOLD = 10  # standby mode is activated


def get_station_mode(hub_status):
    if hub_status["status"] == "online":
        return "CONNECTED"
    else:
        return "SURVIVAL"


# power warnings and pump condition warnings
def get_resource_warning(resources, infrastructure=None):
    warnings = []
    power = resources.get("power")
    farm_lights = None
    pump_condition = None

    if infrastructure and "farm" in infrastructure:
        farm_lights = infrastructure["farm"].get("lights")
    if infrastructure and "water_system" in infrastructure:
        pump_condition = infrastructure["water_system"].get("pump_condition")
    if power <= MAINTENANCE_POWER_THRESHOLD:
        warnings.append("Service/maintenance required.")
    if power <= DEGRADED_POWER_THRESHOLD:
        warnings.append("Degraded power warning. Production reduced by 20%.")
    if power <= CRITICAL_POWER_THRESHOLD:
        warnings.append("Critical power warning.")
    if power <= STANDBY_POWER_THRESHOLD:
        warnings.append("Power low. STANDBY mode activated.")
    if power == 0:
        warnings.append("Total power loss!")

    if pump_condition is not None:
        if pump_condition == 0:
            warnings.append("Pump failure!")
        elif pump_condition <= 50:
            warnings.append("Reduced pump efficiency.")

    if farm_lights is not None:
        if farm_lights == "offline":
            warnings.append("Farm lights failure!")
    return warnings


def get_station_condition(warnings, infrastructure=None):
    warning_count = len(warnings)
    if (
        infrastructure
        and infrastructure.get("water_system", {}).get("pump_condition") == 0
    ):
        return "CRITICAL"
    if warning_count == 0:
        return "STABLE"
    elif warning_count <= 2:
        return "STRAINED"
    else:
        return "CRITICAL"


def get_station_message(station_condition):
    if station_condition == "STABLE":
        return "No active station warnings."
    elif station_condition == "STRAINED":
        return "Operator attention recommended."
    else:
        return "Immediate operator attention required!"


def resource_bar(value):  # Returns a visual representation of resources
    filled = int((value / 100) * 10)
    empty = 10 - filled
    return "[" + "#" * filled + "-" * empty + "]"


# UI part ____________________
def print_simulation_status(
    hub_status,
    station_mode,
    hub_info,
    resources,
    engineering,
    infrastructure,
    show_operator=True,
    auto_mode=False,
    auto_cycle_mode=None,
):
    if hub_status["status"] == "online":
        warnings = get_resource_warning(resources, infrastructure)
        station_condition = get_station_condition(warnings, infrastructure)
        station_message = get_station_message(station_condition)
        title = (
            f"====== {hub_info['hub_name']} {hub_info['hub_version']} "
            f"// Operation Terminal ======"
        )
        hub_line = (
            f"Hub: {hub_status['status'].upper()}  |  "
            f"Cycle: {resources['cycle']}  |  Mode: {station_mode}"
        )
        condition_line = (
            f"Station Condition: {station_condition} (Alerts: {len(warnings)})"
        )
        resource_title = " RESOURCES MONITOR "
        foodwater_line = (
            f"Food:  {resource_bar(resources['food'])}"
            f" {resources['food']:>5.1f} / 100 | "
            f"Water: {resource_bar(resources['water'])}"
            f" {resources['water']:>5.1f} / 100 "
        )
        powerscrap_line = (
            f"Power: {resource_bar(resources['power'])}"
            f" {resources['power']:>5.1f} / 100 | "
            f"Scrap: {resources['scrap']}"
        )
        infrastructure_title = " INFRASTRUCTURE STATUS "
        power_status = (
            "ONLINE" if infrastructure["power_system"]["operational"] else "OFFLINE"
        )
        power_line = (
            f"Power: {power_status:<7}  |  "
            f"Generator: {infrastructure['power_system']['wind_generators'].upper()} --> "
            f"Output: {infrastructure['power_system']['output']}%"
        )
        water_status = (
            "ONLINE" if infrastructure["water_system"]["operational"] else "OFFLINE"
        )
        water_line = (
            f"Water: {water_status:<7}  |  "
            f"Source: {infrastructure['water_system']['source'].upper()}  |  "
            f"Pump: {infrastructure['water_system']['pump'].upper()} "
            f"[{infrastructure['water_system']['pump_condition']:.1f}%]"
        )
        farm_status = "ONLINE" if infrastructure["farm"]["operational"] else "OFFLINE"
        farm_line = (
            f"Farm:  {farm_status:<7}  |  "
            f"Light: {infrastructure['farm']['lights'].upper()}"
        )
        warnings_title = " WARNINGS "

        # Add and set engineering status line
        if engineering is None:
            engineering_status_line = "Engineering: N/A"
        elif engineering["status"] == "repairing":
            engineering_repair_system: str = engineering["repair_system"].upper()
            engineering_status_line = (
                f"Engineering: BUSY | "
                f"Repair System: {engineering_repair_system} | "
                f"Cycle: {engineering['cycle_remaining']}"
            )
        else:
            engineering_status: str = engineering["status"].upper()
            engineering_status_line = f"Engineering: {engineering_status}"

        operator_title = " OPERATOR INTERFACE "
        menu_line1 = f"{'[1] Advance Normal Cycle':<25}  [2] Advance Ration Cycle"
        menu_line2 = f"{'[E] Expedition':<25}  [R] Engineering / Repair"
        menu_line3 = f"{'[M] Sector Map':<25}  [L] Recent Cycle Log"
        menu_line4 = f"{'[A] Ask Adviser':<25}  [Q] Quit"
        menu_line5 = f"{'[T] Toggle Auto Mode':<25}"
        if auto_mode:
            cycle_type = auto_cycle_mode.upper() if auto_cycle_mode else "N/A"
            auto_mode_line = f"Auto Mode: ON | Type: {cycle_type}"
        else:
            auto_mode_line = f"Auto Mode: OFF | Manual Control"

        print("╔" + "═" * 68 + "╗")
        print("║" + f"{title.center(68)}" + "║")
        print("╠" + "═" * 68 + "╣")
        print("║" + " " * 68 + "║")
        print("║" + f" {hub_line.ljust(67)}" + "║")
        print("║" + f" {condition_line.ljust(67)}" + "║")
        print("║" + f" {station_message.ljust(67)}" + "║")
        print("║" + " " * 68 + "║")
        print("╠" + resource_title.center(68, "═") + "╣")
        print("║" + " " * 68 + "║")
        print("║" + f" {foodwater_line.ljust(67)}" + "║")
        print("║" + f" {powerscrap_line.ljust(67)}" + "║")
        print("║" + " " * 68 + "║")
        print("╠" + infrastructure_title.center(68, "═") + "╣")
        print("║" + " " * 68 + "║")
        print("║" + f" {power_line.ljust(67)}" + "║")
        print("║" + f" {water_line.ljust(67)}" + "║")
        print("║" + f" {farm_line.ljust(67)}" + "║")
        print("║" + " " * 68 + "║")
        print("║" + f" {engineering_status_line.ljust(67)}" + "║")
        print("║" + " " * 68 + "║")
        print("╠" + warnings_title.center(68, "═") + "╣")
        print("║" + " " * 68 + "║")
        if warnings:
            for warning in warnings:
                warning_line = f"[!] {warning}"
                print("║" + f" {warning_line.ljust(67)}" + "║")
        else:
            warning_line = "[CLEAR] No warnings"
            print("║" + f" {warning_line.ljust(67)}" + "║")
        print("║" + " " * 68 + "║")
        if show_operator:
            print("╠" + operator_title.center(68, "═") + "╣")
            print("║" + " " * 68 + "║")
            print("║" + f" {auto_mode_line.center(67)}" + "║")
            print("║" + " " * 68 + "║")
            if auto_mode:
                print("║" + f" {'[T] Disable Auto Mode'.ljust(67)}" + "║")
                print("║" + " " * 68 + "║")
                print("║" + f" {'Menu Locked in Auto Mode'.ljust(67)}" + "║")
                print("║" + " " * 68 + "║")
            else:
                print("║" + f" {menu_line1.ljust(67)}" + "║")
                print("║" + f" {menu_line2.ljust(67)}" + "║")
                print("║" + f" {menu_line3.ljust(67)}" + "║")
                print("║" + f" {menu_line4.ljust(67)}" + "║")
                print("║" + f" {menu_line5.ljust(67)}" + "║")
                print("║" + " " * 68 + "║")
            print("╚" + "═" * 68 + "╝")

    else:  # IF hub is offline
        print("Hub: OFFLINE")
        print(f"Station Mode: {station_mode}")
        print(f"Last Known Cycle: {resources['cycle']}")
        print("LAST KNOWN RESOURCES:")
        for resource, amount in resources.items():
            if resource != "cycle":
                print(f"  {resource.capitalize()}: {amount}")
        warnings = get_resource_warning(resources, infrastructure)
        if warnings:
            print("\nWARNING:")
            for warning in warnings:
                print(f"  {warning}")
        print(
            f"Entering survival mode."
            f"\n[ Survival Mode is currently in development ]"
        )


def print_sector_map():
    print(f"""
            ╔═══════════════ RAVEN LINE // SECTOR MAP ═══════════════╗
            ║                                                        ║
            ║                      [ NORTH LIFT ]                    ║
            ║                      Surface Access                    ║
            ║                            ?                           ║
            ║                            ║                           ║
            ║   [ DEPOT-14 ]═══════[ {STATION_NAME:^8} ]═══════[ RELAY-9 ]    ║
            ║    Scrap Yard        HOME STATION          Power       ║
            ║         +                  @                 !         ║
            ║         ║                  ║                           ║
            ║   [ BLACK TUNNEL ]═════[ GARDEN-7 ]═════[ SUMP-6 ]     ║
            ║     Sealed Route        Food Sector       Water        ║
            ║         !                  +                +          ║
            ║                                                        ║
            ║   @ Home   + Available   ! Danger   ? Unknown          ║
            ╚════════════════════════════════════════════════════════╝
          """)
    input("Press Enter to return to the main menu...")


def clear_screen():
    if os.name == "nt":
        subprocess.run("cls", check=False, shell=True)


def run_simulation():  # simulation start
    resources = {
        "cycle": None,
        "food": None,
        "water": None,
        "power": None,
        "scrap": None,
    }
    hub_status = check_hub_health()
    station_mode = get_station_mode(hub_status)
    hub_info = {"hub_name": None, "hub_version": None}
    if hub_status["status"] == "online":
        hub_info = get_hub_info()
        updated_resources = get_resources()
        if updated_resources is not None:
            resources = updated_resources
            save_resources(resources)
        else:
            hub_status["status"] = "offline"
            station_mode = get_station_mode(hub_status)
            cached_resources = load_resources()
            if cached_resources:
                resources = cached_resources
    else:
        cached_resources = load_resources()
        if cached_resources:
            resources = cached_resources

    # MAIN BLOCK
    auto_mode = False  # auto on/off
    auto_cycle_mode = None  # normal or ration
    next_auto_cycle = None  # timestamp for next auto cycle

    if hub_status["status"] == "online":
        while True:
            clear_screen()
            # get engineering status and show in on dashboard
            engineering = get_engineering()
            infrastructure = get_infrastructure()
            if infrastructure is None or engineering is None:
                hub_status["status"] = "offline"
                station_mode = get_station_mode(hub_status)
                print_simulation_status(
                    hub_status,
                    station_mode,
                    hub_info,
                    resources,
                    engineering,
                    infrastructure,
                    auto_mode=auto_mode,
                    auto_cycle_mode=auto_cycle_mode,
                )
                break
            print_simulation_status(
                hub_status,
                station_mode,
                hub_info,
                resources,
                engineering,
                infrastructure,
                auto_mode=auto_mode,
                auto_cycle_mode=auto_cycle_mode,
            )

            # Get user choice based on mode (auto or manual)
            if auto_mode:
                choice = None
                last_time_displayed = None
                while choice is None:
                    if next_auto_cycle is not None:
                        time_remaining = math.ceil(
                            max(0, next_auto_cycle - time.monotonic())
                        )
                        if last_time_displayed != time_remaining:
                            last_time_displayed = time_remaining
                            print(
                                f"\rNext auto cycle in: {time_remaining} seconds".ljust(
                                    50
                                ),
                                end="",
                                flush=True,
                            )
                    # Check for user input or auto cycle trigger
                    if msvcrt.kbhit():  # Check whether a key was pressed
                        key = msvcrt.getwch().lower()
                        if key == "t":
                            choice = "t"
                    # Check the timer independently of keyboard input.
                    if (
                        choice is None
                        and next_auto_cycle is not None
                        and time.monotonic() >= next_auto_cycle
                    ):
                        choice = "__auto_cycle__"
                    time.sleep(0.1)  # Small delay to prevent high CPU usage
                print()  # Move to the next line after auto cycle countdown
            else:
                choice = input("Select an option: ").strip().lower()

            full_cycle_data = None
            cycle_selection = None

            if choice == "1":
                cycle_selection = "normal"
            elif choice == "2":
                cycle_selection = "ration"
            elif choice == "__auto_cycle__" and auto_mode:
                cycle_selection = auto_cycle_mode
            elif choice == "e":
                clear_screen()
                expedition_data = get_expedition()
                if expedition_data is None:
                    print("Failed to retrieve expedition status.")
                    input("\nPress Enter to return...")
                    continue
                elif expedition_data["status"] == "idle":
                    expedition_title = "Expedition Control"
                    status_line = f"Status: {expedition_data['status'].upper()}"
                    control_title = " Dispatch Control "
                    location_title = " Available Locations for Dispatch: "
                    location_1 = "  [1]. Garden-7 (Food Sector)"
                    location_2 = "  [2]. Sump-6 (Water Sector)"
                    location_3 = "  [3]. Depot-14 (Scrap Yard)"

                    print("╔" + "═" * 68 + "╗")
                    print("║" + f" {expedition_title.center(66)} " + "║")
                    print("╠" + "═" * 68 + "╣")
                    print("║" + " " * 68 + "║")
                    print("║" + f" {status_line.ljust(66)} " + "║")
                    print("║" + " " * 68 + "║")
                    print("╠" + control_title.center(68, "═") + "╣")
                    print("║" + " " * 68 + "║")
                    print(
                        "║"
                        + location_title.ljust(
                            68,
                        )
                        + "║"
                    )
                    print("║" + " " * 68 + "║")
                    print("║" + f" {location_1}".ljust(68) + "║")
                    print("║" + f" {location_2}".ljust(68) + "║")
                    print("║" + f" {location_3}".ljust(68) + "║")
                    print("║" + " " * 68 + "║")
                    print("╚" + "═" * 68 + "╝")

                    dispatch_choice = (
                        input("Select a location to dispatch (1-3) or [B] Go back: ")
                        .strip()
                        .lower()
                    )
                    if dispatch_choice == "1":
                        dispatch_location = "garden_7"
                    elif dispatch_choice == "2":
                        dispatch_location = "sump_6"
                    elif dispatch_choice == "3":
                        dispatch_location = "depot_14"
                    elif dispatch_choice == "b":
                        continue
                    else:
                        print("Invalid option. Please try again.")
                        input("\nPress Enter to return...")
                        continue
                    expedition_response = dispatch_expedition(dispatch_location)
                    if expedition_response:
                        print(
                            f"Expedition dispatched to {expedition_response['location']}. "
                            f"Cycle remaining: {expedition_response['cycle_remaining']}."
                        )
                    else:
                        print("Failed to dispatch expedition. Hub connection lost.")
                else:
                    expedition_title = "Expedition Control"
                    status_line = f"Status: {expedition_data['status'].upper()}"
                    location_line = f"Current Location: {expedition_data['location']}"
                    cycles_line = (
                        f"Cycles Remaining: {expedition_data['cycle_remaining']}"
                    )

                    print("╔" + "═" * 68 + "╗")
                    print("║" + f" {expedition_title.center(66)} " + "║")
                    print("╠" + "═" * 68 + "╣")
                    print("║" + " " * 68 + "║")
                    print("║" + f" {status_line.ljust(66)} " + "║")
                    print("║" + f" {location_line.ljust(66)} " + "║")
                    print("║" + f" {cycles_line.ljust(66)} " + "║")
                    print("║" + " " * 68 + "║")
                    print("╚" + "═" * 68 + "╝")
                input("\nPress Enter to return...")
                continue

            # Repair/Engineering Section
            elif choice == "r":  # get_engineering, request_generator_repair
                while True:
                    clear_screen()
                    engineering = get_engineering()

                    if engineering is None:
                        print("Could not retrieve engineering status.")
                        input("\nPress Enter to return...")
                        break

                    # Set screen text based on current engineering state.
                    if engineering["status"] == "available":
                        repair_prompt = "Engineering team available."
                        repair_menu = (
                            f"{'[G] Generator  [P] Pump  [B] Reset Breaker  '}"
                            f"{'[N] Return'}"
                        )
                    elif engineering["repair_system"] == "farm_breaker":
                        repair_prompt = (
                            f"Engineers are currently busy. "
                            f"Resetting circuit breaker."
                        )
                        repair_menu = "[ENTER] Return"
                    else:
                        repair_prompt = (
                            f"Engineers are currently busy. "
                            f"Repairing {engineering['repair_system'].upper()} system."
                        )
                        repair_menu = "[ENTER] Return"

                    engineering_title = " Engineering / Repair "

                    engineering_line1 = (
                        f"{'Status: ' + engineering['status'].upper():<20}" + "  |  "
                        f"Cycle Remaining: {engineering['cycle_remaining']}"
                    )

                    engineering_line2 = (
                        f"{'Repair Target: ' + str(engineering['repair_target']):<20}"
                        + "  |  "
                        f"Scrap: {engineering['scrap']}"
                    )

                    repair_title = " Repair Control "

                    print("╔" + "═" * 68 + "╗")
                    print("║" + engineering_title.center(68, " ") + "║")
                    print("╠" + "═" * 68 + "╣")
                    print("║" + " " * 68 + "║")
                    print("║" + f" {engineering_line1.ljust(66)} " + "║")
                    print("║" + f" {engineering_line2.ljust(66)} " + "║")
                    print("║" + " " * 68 + "║")
                    print("╠" + repair_title.center(68, "═") + "╣")
                    print("║" + " " * 68 + "║")
                    print("║" + f" {repair_prompt.center(66)} " + "║")
                    print("║" + " " * 68 + "║")
                    print("║" + f" {repair_menu.center(66)} " + "║")
                    print("╚" + "═" * 68 + "╝")

                    if engineering["status"] == "available":
                        repair_choice = input("Select an option: ").strip().lower()

                        if repair_choice == "g":
                            repair_response = request_generator_repair()
                        elif repair_choice == "p":
                            repair_response = request_pump_repair()
                        elif repair_choice == "b":
                            repair_response = request_farm_breaker_repair()
                        elif repair_choice == "n":
                            break
                        else:
                            print(
                                "Invalid option, please select 'g', 'p', 'b', or 'n'."
                            )
                            input("\nPress Enter to try again...")
                            continue
                        if repair_response is None:
                            print("Repair request failed.")
                            input("\nPress Enter to return...")
                            break

                        if repair_response["detail"] != "Repair started":
                            print(repair_response["detail"])
                            input("\nPress Enter to continue...")
                        # Refresh resources
                        updated_resources = get_resources()

                        if updated_resources is not None:
                            resources = updated_resources
                        # screen redraws with the updated resources.
                        continue
                    else:
                        input("\nPress Enter to return...")
                        break
                continue

            # Sector map
            elif choice == "m":
                clear_screen()
                print_sector_map()
                continue

            # Recent cycle log
            elif choice == "l":
                clear_screen()
                log_title = " Recent Cycle Log "
                print("─" * 68)
                print(log_title.center(68))
                print("─" * 68)

                recent_history = get_recent_cycle_history()
                if recent_history:
                    for cycle_report in recent_history:
                        cycle_resources = cycle_report["resources"]
                        consumption = cycle_report["consumption"]
                        cycle_number = cycle_resources["cycle"]
                        action = cycle_report["action"]
                        expedition_reward = cycle_report.get("expedition_reward", {})
                        supply = cycle_report.get("supply", {})
                        generator_incident = cycle_report.get("generator_incident")
                        pump_incident = cycle_report.get("pump_incident")
                        expedition_collected = cycle_report.get("expedition_collected")
                        expedition_event = cycle_report.get("expedition_event")

                        cycle_line = f"Cycle {cycle_number} | {action.upper()}"
                        resources_line = (
                            f"Food: {cycle_resources['food']} | "
                            f"Water: {cycle_resources['water']} | "
                            f"Power: {cycle_resources['power']} | "
                            f"Scrap: {cycle_resources['scrap']}"
                        )

                        consumption_part = []
                        for r, a in consumption.items():
                            if a > 0:
                                consumption_part.append(f"{r.capitalize()} -{a}")
                        flow_line = "Consumed: " + " / ".join(consumption_part)

                        if sum(supply.values()) > 0:
                            supply_part = []
                            for r, a in supply.items():
                                if a > 0:
                                    supply_part.append(f"{r.capitalize()} +{a}")
                            flow_line += " | Supply: " + " / ".join(supply_part)
                        print(f"\n{cycle_line}")
                        print(resources_line)
                        print(flow_line)
                        if generator_incident is not None:
                            event = generator_incident["event"]
                            damage = generator_incident["actual_damage"]
                            print(f"GEN FAULT: {event} (-{damage})")

                        if pump_incident is not None:
                            event = pump_incident["event"]
                            damage = pump_incident["actual_damage"]
                            print(f"PUMP FAULT: {event} (-{damage})")

                        if expedition_collected is not None:
                            for resource, amount in expedition_collected.items():
                                if amount > 0:
                                    print(
                                        f"Expedition Gathered: {resource.capitalize()} "
                                        f"+{amount}"
                                    )

                        if expedition_event is not None:
                            description = expedition_event["description"]
                            print(f"Field Report: {description}")
                            if "reward_modifier" in expedition_event:
                                # add resource name to indicate which resource is affected
                                reward_modifier = expedition_event["reward_modifier"]
                                resource = expedition_event.get(
                                    "resource", ""
                                ).capitalize()
                                if expedition_event.get("total_loss", False):
                                    print(f"Recovered: 0 {resource}")
                                else:
                                    print(
                                        f"Supply Impact: {reward_modifier:+g} {resource}"
                                    )
                            if "delay_cycles" in expedition_event:
                                delay = expedition_event["delay_cycles"]
                                print(f"Delay: {delay} cycle(s)")

                        if sum(expedition_reward.values()) > 0:
                            reward_part = []
                            for r, a in expedition_reward.items():
                                if a > 0:
                                    reward_part.append(f"{r.capitalize()} +{a}")
                            print("Expedition Reward: " + " / ".join(reward_part))
                        print("-" * 68)
                    input("\nPress Enter to return...")
                else:
                    print("No recent cycle history available.")
                    input("\nPress Enter to return...")
                continue

            elif choice == "a":
                clear_screen()
                print_simulation_status(
                    hub_status,
                    station_mode,
                    hub_info,
                    resources,
                    engineering,
                    infrastructure,
                    show_operator=False,
                    auto_mode=auto_mode,
                    auto_cycle_mode=auto_cycle_mode,
                )
                adviser_input = build_adviser_input()
                if adviser_input is None:
                    input_text = "Adviser not available (cycle history is empty)"
                    print("\n" + " ..." + input_text.ljust(65) + " ")
                    input("\nPress Enter to return...")
                else:
                    adviser_title = " Adviser Console "
                    print("╠" + "═" * 68 + "╣")
                    print("║" + adviser_title.center(68) + "║")
                    print("╠" + "─" * 68 + "╣")
                    print("║" + " Adviser Response: ".ljust(68) + "║")

                    adviser_response = run_adviser(adviser_input)
                    if adviser_response is None:
                        adviser_text = "Adviser unavailable. Check Ollama connection."
                    else:
                        adviser_text = adviser_response["message"]["content"]
                    wrapped_text = textwrap.wrap(adviser_text, width=66)

                    for line in wrapped_text:
                        print("║" + f" {line.ljust(66)} " + "║")
                    print("╚" + "─" * 68 + "╝")

                    input("\nPress Enter to return...")
                continue
            elif choice == "t":

                # msvcrt check for windows
                if msvcrt is None:
                    print("Currently, Auto mode is only available on Windows.")
                    input("\nPress Enter to return...")
                    continue

                if auto_mode:
                    auto_mode = False
                    auto_cycle_mode = None
                else:
                    while True:
                        selection = (
                            input(
                                "Select auto cycle mode (1: Normal / 2: Ration / B: Back): "
                            )
                            .strip()
                            .lower()
                        )
                        if selection == "1":
                            auto_cycle_mode = "normal"
                            auto_mode = True
                            break
                        elif selection == "2":
                            auto_cycle_mode = "ration"
                            auto_mode = True
                            break
                        elif selection == "b":
                            auto_mode = False
                            auto_cycle_mode = None
                            break
                        else:
                            clear_screen()
                            print_simulation_status(
                                hub_status,
                                station_mode,
                                hub_info,
                                resources,
                                engineering,
                                infrastructure,
                                auto_mode=auto_mode,
                                auto_cycle_mode=auto_cycle_mode,
                            )

                            print("Invalid selection. Please try again.")
                if auto_mode:
                    next_auto_cycle = time.monotonic() + AUTO_CYCLE_INTERVAL
                else:
                    next_auto_cycle = None
                continue
            elif choice == "q":
                print("Session ended.")
                break
            else:
                print("Invalid option. Please try again.")
                input("\nPress Enter to return...")
                continue

            if cycle_selection is not None:
                full_cycle_data = advance_cycle(cycle_selection)

            if full_cycle_data:
                resources = full_cycle_data["resources"]
                power_degradation = full_cycle_data["power_degradation"]
                pump_degradation = full_cycle_data["pump_degradation"]
                generator_incident = full_cycle_data.get("generator_incident")
                pump_incident = full_cycle_data.get("pump_incident")
                expedition_collected = full_cycle_data.get("expedition_collected")
                expedition_event = full_cycle_data.get("expedition_event")
                clear_screen()

                cycles_title = " Cycle Report "
                operation_line = full_cycle_data["action"].upper()
                consumption_line = " | ".join(
                    f"{resource.capitalize()}: -{amount:g}"
                    for resource, amount in full_cycle_data["consumption"].items()
                    if amount > 0
                )
                supply_line = " | ".join(
                    f"{resource.capitalize()}: +{amount:g}"
                    for resource, amount in full_cycle_data["supply"].items()
                    if amount > 0
                )
                power_line = (
                    f"Power Degradation: -{power_degradation:g}"
                    if power_degradation > 0
                    else ""
                )
                pump_line = (
                    f"Pump Degradation: -{pump_degradation:g}"
                    if pump_degradation > 0
                    else ""
                )
                rewards_line = " | ".join(
                    f"{resource.capitalize()}: +{amount:g}"
                    for resource, amount in full_cycle_data["expedition_reward"].items()
                    if amount > 0
                )

                print("╔" + "═" * 68 + "╗")
                print("║" + cycles_title.center(68) + "║")
                print("╠" + "═" * 68 + "╣")
                print("║" + f" Operation: {operation_line}".ljust(68) + "║")
                if consumption_line:
                    print("║" + f" Consumed: {consumption_line}".ljust(68) + "║")
                if supply_line:
                    print("║" + f" Supplied: {supply_line}".ljust(68) + "║")
                if power_line:
                    print("║" + f" {power_line}".ljust(68) + "║")
                if pump_line:
                    print("║" + f" {pump_line}".ljust(68) + "║")
                if expedition_collected is not None:
                    for resource, amount in expedition_collected.items():
                        if amount > 0:
                            collected = (
                                f" Expedition Gathered: {resource.capitalize()}: "
                                f"+{amount:g}"
                            )
                            print("║" + collected.ljust(68) + "║")
                if expedition_event:
                    description = expedition_event["description"]
                    print("║" + f" Field Report: {description}".ljust(68) + "║")
                    if "reward_modifier" in expedition_event:
                        modifier = expedition_event["reward_modifier"]
                        resource = expedition_event.get("resource", "").capitalize()
                        if expedition_event.get("total_loss", False):
                            impact = f" Recovered: 0 {resource}"
                        else:
                            impact = f" Supply Impact: {modifier:+g} {resource}"
                        print("║" + impact.ljust(68) + "║")
                    if "delay_cycles" in expedition_event:
                        delay = expedition_event["delay_cycles"]
                        delay_line = f" Delay: {delay} cycle(s)"
                        print("║" + delay_line.ljust(68) + "║")
                if generator_incident is not None:
                    event = generator_incident["event"]
                    actual_damage = generator_incident["actual_damage"]
                    print(
                        "║" + f" GEN FAULT: {event} (-{actual_damage})".ljust(68) + "║"
                    )
                if pump_incident is not None:
                    event = pump_incident["event"]
                    actual_damage = pump_incident["actual_damage"]
                    print(
                        "║" + f" PUMP FAULT: {event} (-{actual_damage})".ljust(68) + "║"
                    )
                if rewards_line:
                    print("║" + f" Expedition Rewards: {rewards_line}".ljust(68) + "║")
                print("╚" + "═" * 68 + "╝")

                expedition_data = get_expedition()
                direction = "at"

                if expedition_data is not None:
                    if expedition_data["status"] == "outbound":
                        direction = "to"
                    elif expedition_data["status"] == "returning":
                        direction = "from"

                    if expedition_data["status"] != "idle":
                        print(
                            f"Expedition Status: {expedition_data['status'].upper()} "
                            f"{direction} {expedition_data['location']}. "
                            f"Cycle Remaining: {expedition_data['cycle_remaining']}."
                        )

                # get updated infrastructure data
                infrastructure = full_cycle_data["infrastructure"]
                # Calculate warnings and save station condition
                warnings = get_resource_warning(resources, infrastructure)
                station_condition = get_station_condition(warnings, infrastructure)
                full_cycle_data["warnings"] = warnings
                full_cycle_data["station_condition"] = station_condition

                save_resources(resources)
                add_cycle_report(full_cycle_data)
                print("Cycle advanced.")

                if choice == "__auto_cycle__":
                    cycle_finished = time.monotonic()
                    report_deadline = cycle_finished + AUTO_REPORT_DURATION
                    print("Press [T] to disable auto mode")
                    while time.monotonic() < report_deadline:
                        if msvcrt.kbhit():
                            key = msvcrt.getwch().lower()
                            if key == "t":
                                print("\nAuto mode disabled.")
                                auto_mode = False
                                auto_cycle_mode = None
                                next_auto_cycle = None
                                input("\nPress Enter to continue...")
                                break
                        time.sleep(0.1)  # Small delay
                    if auto_mode:
                        next_auto_cycle = time.monotonic() + AUTO_CYCLE_INTERVAL
                else:
                    input("\nPress Enter to return...")
            else:
                clear_screen()
                print("Hub connection lost. Cycle not advanced.")
                hub_status["status"] = "offline"
                station_mode = get_station_mode(hub_status)
                print_simulation_status(
                    hub_status,
                    station_mode,
                    hub_info,
                    resources,
                    engineering,
                    infrastructure,
                    auto_mode=auto_mode,
                    auto_cycle_mode=auto_cycle_mode,
                )
                break
    else:
        # If the hub is offline
        clear_screen()
        print_simulation_status(
            hub_status,
            station_mode,
            hub_info,
            resources,
            engineering=None,
            infrastructure=None,
            auto_mode=auto_mode,
            auto_cycle_mode=auto_cycle_mode,
        )
        input("\nPress Enter to return...")


if __name__ == "__main__":
    run_simulation()
