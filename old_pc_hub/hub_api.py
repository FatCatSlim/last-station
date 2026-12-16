import json
import random
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

HUB_STATE_FILE = Path(__file__).parent / "hub_state.json"

# Power System Settings
POWER_CAPACITY = 100
MIN_INFRASTRUCTURE_POWER = 11
GENERATOR_DEGRADATION_MAX = 0.5
GENERATOR_DEGRADATION_MIN = 0.1

# Water and Food Storage Settings
WATER_TANK_CAPACITY = 100
FOOD_STORAGE_CAPACITY = 100
# Water System Degradation Settings
PUMP_DEGRADATION_MAX = 0.5
PUMP_DEGRADATION_MIN = 0.1

# Farm Lights Failure Probability
FARM_LIGHTS_FAILURE_PROBABILITY = 0.0005  # = 0.05% chance of failure per cycle

# Consumption and Production Rates
MIN_NORMAL_FOOD_CONSUMPTION = 1.8
MAX_NORMAL_FOOD_CONSUMPTION = 2.2

MIN_RATION_FOOD_CONSUMPTION = 0.8
MAX_RATION_FOOD_CONSUMPTION = 1.2

MIN_NORMAL_FOOD_PRODUCTION = 2.5
MAX_NORMAL_FOOD_PRODUCTION = 3.5

MIN_NORMAL_WATER_CONSUMPTION = 2.8
MAX_NORMAL_WATER_CONSUMPTION = 3.2

MIN_RATION_WATER_CONSUMPTION = 1.8
MAX_RATION_WATER_CONSUMPTION = 2.2

MIN_NORMAL_WATER_PRODUCTION = 3.5
MAX_NORMAL_WATER_PRODUCTION = 4.5

# Expedition Duration
EXPEDITION_CYCLE_DURATION = 3

# Expedition reward rules based on location
EXPEDITION_REWARD_RULES = {
    "garden_7": {
        "resource": "food",
        "min_reward": 6,
        "max_reward": 10,
    },
    "sump_6": {
        "resource": "water",
        "min_reward": 8,
        "max_reward": 12,
    },
    "depot_14": {
        "resource": "scrap",
        "min_reward": 3,
        "max_reward": 5,
    },
}

EXPEDITION_EVENT_PROBABILITY = 0.25  # Set to 0 to disable expedition events

EXPEDITION_EVENT_RULES = {
    "garden_7": [
        {
            "event_id": "additional_food",
            "description": "Additional food supplies found.",
            "reward_modifier": 2,
            "weight": 8,
        },
        {
            "event_id": "hidden_storage",
            "description": "Team discovered a hidden storage compartment.",
            "reward_modifier": 3,
            "weight": 8,
        },
        {
            "event_id": "abandoned_rations",
            "description": "Abandoned emergency rations recovered.",
            "reward_modifier": 1,
            "weight": 8,
        },
        {
            "event_id": "contaminated_food",
            "description": "Contaminated food supplies discarded.",
            "reward_modifier": -2,
            "weight": 4,
        },
        {
            "event_id": "damaged_packaging",
            "description": "Damaged food containers discovered.",
            "reward_modifier": -1,
            "weight": 4,
        },
        {
            "event_id": "spoiled_supplies",
            "description": "Part of the recovered food is spoiled.",
            "reward_modifier": -3,
            "weight": 4,
        },
        {
            "event_id": "complete_contamination",
            "description": "Complete food contamination.",
            "total_loss": True,
            "weight": 1,
        },
        {
            "event_id": "collapsed_passage",
            "description": "Collapsed passage blocks the return route.",
            "delay_cycles": 1,
            "weight": 2,
        },
        {
            "event_id": "abandoned_facilities",
            "description": "Team located abandoned research facilities.",
            "discovery": True,
            "weight": 5,
        },
    ],
    "sump_6": [
        {
            "event_id": "sealed_containers",
            "description": "Sealed water containers recovered.",
            "reward_modifier": 2,
            "weight": 8,
        },
        {
            "event_id": "reserve_tank",
            "description": "Team discovered an isolated reserve tank.",
            "reward_modifier": 3,
            "weight": 8,
        },
        {
            "event_id": "emergency_water",
            "description": "Emergency water supplies recovered.",
            "reward_modifier": 1,
            "weight": 8,
        },
        {
            "event_id": "leaking_containers",
            "description": "Water lost through damaged containers.",
            "reward_modifier": -2,
            "weight": 4,
        },
        {
            "event_id": "contaminated_water",
            "description": "Contaminated water supplies discarded.",
            "reward_modifier": -3,
            "weight": 4,
        },
        {
            "event_id": "damaged_valve",
            "description": "A damaged valve caused water loss.",
            "reward_modifier": -1,
            "weight": 4,
        },
        {
            "event_id": "poisoned_water",
            "description": "All recovered water is unsafe to drink.",
            "total_loss": True,
            "weight": 1,
        },
        {
            "event_id": "flooded_tunnel",
            "description": "Flooded tunnel forces an alternative route.",
            "delay_cycles": 1,
            "weight": 2,
        },
        {
            "event_id": "unknown_signals",
            "description": "Unknown radio signals detected underground.",
            "discovery": True,
            "weight": 5,
        },
    ],
    "depot_14": [
        {
            "event_id": "spare_parts",
            "description": "Additional spare parts found.",
            "reward_modifier": 1,
            "weight": 8,
        },
        {
            "event_id": "hidden_compartment",
            "description": "Team discovered a hidden maintenance compartment.",
            "reward_modifier": 2,
            "weight": 8,
        },
        {
            "event_id": "salvaged_components",
            "description": "Usable components recovered from abandoned equipment.",
            "reward_modifier": 1,
            "weight": 8,
        },
        {
            "event_id": "corroded_parts",
            "description": "Corroded components discarded.",
            "reward_modifier": -1,
            "weight": 4,
        },
        {
            "event_id": "damaged_equipment",
            "description": "Recovered equipment found beyond repair.",
            "reward_modifier": -2,
            "weight": 4,
        },
        {
            "event_id": "unusable_components",
            "description": "Inspection identified unusable components.",
            "reward_modifier": -1,
            "weight": 4,
        },
        {
            "event_id": "junk_components",
            "description": "All recovered components are junk.",
            "total_loss": True,
            "weight": 1,
        },
        {
            "event_id": "equipment_failure",
            "description": "Transport equipment requires repairs.",
            "delay_cycles": 1,
            "weight": 2,
        },
        {
            "event_id": "archived_documents",
            "description": "Team recovered classified documents.",
            "discovery": True,
            "weight": 5,
        },
    ],
}

# Generator Repair Settings
GENERATOR_REPAIR_RULES = {
    "minor": {"min_power": 51, "cycles": 2, "scrap": 4},
    "moderate": {"min_power": 11, "cycles": 3, "scrap": 6},
    "major": {"min_power": 1, "cycles": 4, "scrap": 8},
    "offline": {"min_power": 0, "cycles": 6, "scrap": 10},
}

# Pump Repair Settings
PUMP_REPAIR_RULES = {
    "minor": {"min_condition": 50.1, "cycles": 2, "scrap": 4},
    "major": {"min_condition": 0.1, "cycles": 3, "scrap": 6},
    "failed": {"min_condition": 0, "cycles": 4, "scrap": 8},
}

# Farm Breaker Repair Settings
FARM_BREAKER_REPAIR_RULES = {
    "cycles": 1,
    "scrap": 0,
}

# Generator Incident Settings
GENERATOR_INCIDENT_RULES = {
    "probability": 0.005,
    "min_damage": 10.0,
    "max_damage": 30.0,
    "events": [
        "Voltage regulator failure",
        "Electrical short",
        "Cooling system failure",
        "Mechanical malfunction",
    ],
}


# Pump Incident Settings
PUMP_INCIDENT_RULES = {
    "probability": 0.005,
    "min_damage": 10.0,
    "max_damage": 30.0,
    "events": [
        "Bearing damage",
        "Motor overheating",
        "Impeller damage",
        "Pressure overload",
    ],
}


def load_hub_state():
    with open(HUB_STATE_FILE, "r") as f:
        return json.load(f)


def save_hub_state(state):
    with open(HUB_STATE_FILE, "w") as f:
        json.dump(state, f, indent=4)


class HubHealthResponse(BaseModel):
    status: Literal["online", "offline"]  # only two possible values for status allowed
    hub_name: str
    hub_version: str


class HubInfoResponse(BaseModel):
    hub_name: str
    hub_version: str


class ResourceStatusResponse(BaseModel):
    cycle: int
    food: float
    water: float
    power: float
    scrap: int


class ResourceChange(BaseModel):
    food: float
    water: float
    power: float
    scrap: int


class CycleAdvanceRequest(BaseModel):
    action: Literal["normal", "ration"]


class ExpeditionDispatchRequest(BaseModel):
    location: Literal["garden_7", "sump_6", "depot_14"]


class ExpeditionDispatchResponse(BaseModel):
    status: str
    location: str | None
    cycle_remaining: int


# repair response model
class EngineeringResponse(BaseModel):
    detail: str
    status: Literal["available", "repairing"]
    repair_system: Literal["generator", "pump", "farm_breaker"] | None
    cycle_remaining: int
    repair_target: float
    scrap: int


# infrastructure response models
class FarmInfrastructureResponse(BaseModel):
    status: Literal["online", "offline"]
    lights: Literal["online", "offline"]
    operational: bool


class WaterSystemResponse(BaseModel):
    source: Literal["available", "unavailable"]
    pump: Literal["online", "offline"]
    pump_condition: float
    operational: bool


class PowerSystemResponse(BaseModel):
    wind_generators: Literal["online", "offline"]
    output: float
    operational: bool


class InfrastructureResponse(BaseModel):
    farm: FarmInfrastructureResponse
    water_system: WaterSystemResponse
    power_system: PowerSystemResponse


class CycleAdvanceResponse(BaseModel):
    action: Literal["normal", "ration"]
    resources: ResourceStatusResponse
    supply: ResourceChange
    consumption: ResourceChange
    power_degradation: float
    pump_degradation: float
    generator_incident: dict | None
    pump_incident: dict | None
    expedition: ExpeditionDispatchResponse
    expedition_reward: ResourceChange
    expedition_collected: ResourceChange | None
    expedition_event: dict | None
    infrastructure: InfrastructureResponse
    engineering: EngineeringResponse


def get_consumption(action):
    if action == "ration":
        return {
            "food": round(
                random.uniform(
                    MIN_RATION_FOOD_CONSUMPTION, MAX_RATION_FOOD_CONSUMPTION
                ),
                2,
            ),
            "water": round(
                random.uniform(
                    MIN_RATION_WATER_CONSUMPTION, MAX_RATION_WATER_CONSUMPTION
                ),
                2,
            ),
            "power": 0,
            "scrap": 0,
        }
    return {
        "food": round(
            random.uniform(MIN_NORMAL_FOOD_CONSUMPTION, MAX_NORMAL_FOOD_CONSUMPTION), 2
        ),
        "water": round(
            random.uniform(MIN_NORMAL_WATER_CONSUMPTION, MAX_NORMAL_WATER_CONSUMPTION),
            2,
        ),
        "power": 0,
        "scrap": 0,
    }


def get_expedition_reward(location):
    """
    Generate and return a random expedition reward for the given location.
    Does not modify station state.
    """
    rewards = {"food": 0, "water": 0, "power": 0, "scrap": 0}
    rules = EXPEDITION_REWARD_RULES[location]
    if rules:
        amount = random.randint(rules["min_reward"], rules["max_reward"])
        rewards[rules["resource"]] = amount
    return rewards


def get_expedition_event(location):
    """
    Return a random expedition event or None.
    Select events according to their relative weights.
    Include the associated resource for resource-affecting events.
    """
    events = EXPEDITION_EVENT_RULES[location]
    if not events or random.random() >= EXPEDITION_EVENT_PROBABILITY:
        return None
    weights = []
    for event in events:
        weights.append(event["weight"])
    event = random.choices(events, weights=weights, k=1)[0].copy()
    if event.get("total_loss", False) or "reward_modifier" in event:
        event["resource"] = EXPEDITION_REWARD_RULES[location]["resource"]
    return event


def apply_expedition_event(location, reward, event):
    """
    Apply an expedition event to a copy of the reward dictionary.
    Prevent negative resource amounts.
    Return the modified reward.
    """
    reward = reward.copy()
    if event is None:
        return reward
    resource = EXPEDITION_REWARD_RULES[location]["resource"]
    if event.get("total_loss", False):
        reward[resource] = 0
    elif "reward_modifier" in event:
        reward[resource] += event["reward_modifier"]
        reward[resource] = max(0, reward[resource])
    return reward


# helper for power check
def get_current_power():
    if power_system_operational():
        return hub_state["infrastructure"]["power_system"]["output"]
    return 0


def power_system_operational():
    return bool(
        hub_state["infrastructure"]["power_system"]["wind_generators"] == "online"
        and hub_state["infrastructure"]["power_system"]["output"] > 0
    )


def water_system_operational():
    pump_under_repair = (
        hub_state["engineering"]["status"] == "repairing"
        and hub_state["engineering"]["repair_system"] == "pump"
    )

    if (
        hub_state["infrastructure"]["water_system"]["source"] == "available"
        and hub_state["infrastructure"]["water_system"]["pump"] == "online"
        and hub_state["infrastructure"]["water_system"]["pump_condition"] > 0
        and get_current_power() >= MIN_INFRASTRUCTURE_POWER
        and not pump_under_repair
    ):
        return True
    return False


def farm_system_operational():
    if (
        hub_state["infrastructure"]["farm"]["status"] == "online"
        and hub_state["infrastructure"]["farm"]["lights"] == "online"
        and water_system_operational()
        and get_current_power() >= MIN_INFRASTRUCTURE_POWER
    ):
        return True
    return False


def get_production_efficiency():
    if get_current_power() > 50:
        return 1.0
    elif get_current_power() >= 11:
        return 0.8
    else:
        return 0.0


def get_pump_efficiency():
    pump_condition = hub_state["infrastructure"]["water_system"]["pump_condition"]
    if pump_condition > 50:
        return 1.0
    elif pump_condition > 0:
        return 0.8
    else:
        return 0.0


def get_generator_degradation():
    degradation = round(
        random.uniform(GENERATOR_DEGRADATION_MIN, GENERATOR_DEGRADATION_MAX), 1
    )
    gen_output = round(get_current_power() - degradation, 1)
    if gen_output > 0:
        hub_state["infrastructure"]["power_system"]["output"] = gen_output
    else:
        hub_state["infrastructure"]["power_system"]["output"] = 0
    return degradation


def get_pump_degradation():
    original_condition = hub_state["infrastructure"]["water_system"]["pump_condition"]
    degradation = round(random.uniform(PUMP_DEGRADATION_MIN, PUMP_DEGRADATION_MAX), 1)
    pump_condition = round(
        hub_state["infrastructure"]["water_system"]["pump_condition"] - degradation, 1
    )
    if pump_condition > 0:
        hub_state["infrastructure"]["water_system"]["pump_condition"] = pump_condition
    else:
        hub_state["infrastructure"]["water_system"]["pump_condition"] = 0
    return round(
        original_condition
        - hub_state["infrastructure"]["water_system"]["pump_condition"],
        1,
    )


# incidents section
def get_equipment_incidents(rules):
    incident_occurred = random.random() < rules["probability"]
    if incident_occurred:
        event = random.choice(rules["events"])
        damage = round(random.uniform(rules["min_damage"], rules["max_damage"]), 1)
        return {
            "event": event,
            "damage": damage,
        }
    return None


# generator degradation and repair
def update_repair_status():
    if hub_state["engineering"]["status"] == "repairing":
        hub_state["engineering"]["cycle_remaining"] -= 1

        if hub_state["engineering"]["cycle_remaining"] <= 0:
            if hub_state["engineering"]["repair_system"] == "generator":
                hub_state["infrastructure"]["power_system"]["output"] = hub_state[
                    "engineering"
                ]["repair_target"]
            elif hub_state["engineering"]["repair_system"] == "pump":
                hub_state["infrastructure"]["water_system"]["pump_condition"] = (
                    hub_state["engineering"]["repair_target"]
                )
            elif hub_state["engineering"]["repair_system"] == "farm_breaker":
                hub_state["infrastructure"]["farm"]["lights"] = "online"
            # Reset the repair system after completing the repair
            hub_state["engineering"]["status"] = "available"
            hub_state["engineering"]["cycle_remaining"] = 0
            hub_state["engineering"]["repair_target"] = 0
            hub_state["engineering"]["repair_system"] = None

    return {
        "status": hub_state["engineering"]["status"],
        "cycle_remaining": hub_state["engineering"]["cycle_remaining"],
        "repair_target": hub_state["engineering"]["repair_target"],
    }


def start_generator_repair():
    if hub_state["engineering"]["status"] == "repairing":
        return "Repair already in progress"
    generator_output = hub_state["infrastructure"]["power_system"]["output"]
    scrap = hub_state["resources"]["scrap"]
    if generator_output >= POWER_CAPACITY:
        return "Generator does not need repair"

    if generator_output >= GENERATOR_REPAIR_RULES["minor"]["min_power"]:
        repair_cycles = GENERATOR_REPAIR_RULES["minor"]["cycles"]
        required_scrap = GENERATOR_REPAIR_RULES["minor"]["scrap"]
    elif generator_output >= GENERATOR_REPAIR_RULES["moderate"]["min_power"]:
        repair_cycles = GENERATOR_REPAIR_RULES["moderate"]["cycles"]
        required_scrap = GENERATOR_REPAIR_RULES["moderate"]["scrap"]
    elif generator_output >= GENERATOR_REPAIR_RULES["major"]["min_power"]:
        repair_cycles = GENERATOR_REPAIR_RULES["major"]["cycles"]
        required_scrap = GENERATOR_REPAIR_RULES["major"]["scrap"]
    else:
        repair_cycles = GENERATOR_REPAIR_RULES["offline"]["cycles"]
        required_scrap = GENERATOR_REPAIR_RULES["offline"]["scrap"]

    if scrap < required_scrap:
        return "Not enough scrap to start repair"
    hub_state["resources"]["scrap"] -= required_scrap
    repair_target = POWER_CAPACITY
    hub_state["engineering"]["status"] = "repairing"
    hub_state["engineering"]["cycle_remaining"] = repair_cycles
    hub_state["engineering"]["repair_target"] = repair_target
    hub_state["engineering"]["repair_system"] = "generator"
    return "Repair started"


def start_pump_repair():
    if hub_state["engineering"]["status"] == "repairing":
        return "Repair already in progress"
    pump_condition = hub_state["infrastructure"]["water_system"]["pump_condition"]
    scrap = hub_state["resources"]["scrap"]
    if pump_condition >= 100:
        return "Pump does not need repair"

    if pump_condition >= PUMP_REPAIR_RULES["minor"]["min_condition"]:
        repair_cycles = PUMP_REPAIR_RULES["minor"]["cycles"]
        required_scrap = PUMP_REPAIR_RULES["minor"]["scrap"]
    elif pump_condition >= PUMP_REPAIR_RULES["major"]["min_condition"]:
        repair_cycles = PUMP_REPAIR_RULES["major"]["cycles"]
        required_scrap = PUMP_REPAIR_RULES["major"]["scrap"]
    else:
        repair_cycles = PUMP_REPAIR_RULES["failed"]["cycles"]
        required_scrap = PUMP_REPAIR_RULES["failed"]["scrap"]

    if scrap < required_scrap:
        return "Not enough scrap to start repair"
    hub_state["resources"]["scrap"] -= required_scrap
    repair_target = 100
    hub_state["engineering"]["status"] = "repairing"
    hub_state["engineering"]["cycle_remaining"] = repair_cycles
    hub_state["engineering"]["repair_target"] = repair_target
    hub_state["engineering"]["repair_system"] = "pump"
    return "Repair started"


# Farm breaker repair
def start_farm_breaker_repair():
    if hub_state["engineering"]["status"] == "repairing":
        return "Repair already in progress"
    farm_lights = hub_state["infrastructure"]["farm"]["lights"]
    scrap = hub_state["resources"]["scrap"]
    if farm_lights == "online":
        return "Farm breaker does not need reset"

    repair_cycles = FARM_BREAKER_REPAIR_RULES["cycles"]
    required_scrap = FARM_BREAKER_REPAIR_RULES["scrap"]

    if scrap < required_scrap:
        return "Not enough scrap to start repair"
    hub_state["resources"]["scrap"] -= required_scrap
    hub_state["engineering"]["status"] = "repairing"
    hub_state["engineering"]["cycle_remaining"] = repair_cycles
    hub_state["engineering"]["repair_target"] = 0.0
    hub_state["engineering"]["repair_system"] = "farm_breaker"
    return "Repair started"


app = FastAPI()  # create a api instance

hub_state = load_hub_state()
hub_resources = hub_state["resources"]


@app.get("/health", response_model=HubHealthResponse)  # get endpoint for health check
def health_check():
    return {"status": "online", "hub_name": "RAVEN-HUB", "hub_version": "0.1"}


@app.get("/hub-info", response_model=HubInfoResponse)  # get endpoint for hub info
def get_hub_info():
    return {"hub_name": "RAVEN-HUB", "hub_version": "0.1"}


@app.get(
    "/resources", response_model=ResourceStatusResponse
)  # get endpoint for resource status
def get_resources():
    hub_resources["power"] = get_current_power()
    return hub_resources


@app.get(
    "/expedition", response_model=ExpeditionDispatchResponse
)  # get endpoint for expedition status
def get_expedition():
    expedition = hub_state["expedition"]
    return expedition


@app.get(
    "/infrastructure", response_model=InfrastructureResponse
)  # get endpoint for infrastructure status
def get_infrastructure():
    infrastructure = hub_state["infrastructure"]
    return {
        "farm": {
            "status": infrastructure["farm"]["status"],
            "lights": infrastructure["farm"]["lights"],
            "operational": farm_system_operational(),
        },
        "water_system": {
            "source": infrastructure["water_system"]["source"],
            "pump": infrastructure["water_system"]["pump"],
            "pump_condition": infrastructure["water_system"]["pump_condition"],
            "operational": water_system_operational(),
        },
        "power_system": {
            "wind_generators": infrastructure["power_system"]["wind_generators"],
            "output": infrastructure["power_system"]["output"],
            "operational": power_system_operational(),
        },
    }


@app.get(
    "/engineering", response_model=EngineeringResponse
)  # get endpoint for engineering status
def get_engineering_status():
    return {
        "detail": "Engineering status",
        "status": hub_state["engineering"]["status"],
        "repair_system": hub_state["engineering"]["repair_system"],
        "cycle_remaining": hub_state["engineering"]["cycle_remaining"],
        "repair_target": hub_state["engineering"]["repair_target"],
        "scrap": hub_state["resources"]["scrap"],
    }


@app.post("/expedition/dispatch", response_model=ExpeditionDispatchResponse)
def dispatch_expedition(request: ExpeditionDispatchRequest):
    """
    Dispatch an expedition to the requested location.
    Initialize the expedition state and save it to the Hub.
    """
    expedition = hub_state["expedition"]
    if expedition["status"] != "idle":
        raise HTTPException(
            status_code=409, detail="Expedition team is already active."
        )
    expedition["status"] = "outbound"
    expedition["location"] = request.location
    expedition["cycle_remaining"] = EXPEDITION_CYCLE_DURATION
    expedition["collected_rewards"] = None
    expedition["selected_event"] = None
    save_hub_state(hub_state)
    return expedition


@app.post(
    "/engineering/repair", response_model=EngineeringResponse
)  # post endpoint for initiating repair
def repair_generator():
    repair_result = start_generator_repair()
    if repair_result == "Repair started":
        save_hub_state(hub_state)
    return {
        "detail": repair_result,
        "status": hub_state["engineering"]["status"],
        "cycle_remaining": hub_state["engineering"]["cycle_remaining"],
        "repair_target": hub_state["engineering"]["repair_target"],
        "repair_system": hub_state["engineering"]["repair_system"],
        "scrap": hub_state["resources"]["scrap"],
    }


@app.post(
    "/engineering/repair-pump", response_model=EngineeringResponse
)  # post endpoint for initiating pump repair
def repair_pump():
    repair_result = start_pump_repair()
    if repair_result == "Repair started":
        save_hub_state(hub_state)
    return {
        "detail": repair_result,
        "status": hub_state["engineering"]["status"],
        "cycle_remaining": hub_state["engineering"]["cycle_remaining"],
        "repair_target": hub_state["engineering"]["repair_target"],
        "repair_system": hub_state["engineering"]["repair_system"],
        "scrap": hub_state["resources"]["scrap"],
    }


@app.post(
    "/engineering/reset-farm-breaker", response_model=EngineeringResponse
)  # post endpoint for resetting farm breaker
def reset_farm_breaker():
    repair_result = start_farm_breaker_repair()
    if repair_result == "Repair started":
        save_hub_state(hub_state)
    return {
        "detail": repair_result,
        "status": hub_state["engineering"]["status"],
        "cycle_remaining": hub_state["engineering"]["cycle_remaining"],
        "repair_target": hub_state["engineering"]["repair_target"],
        "repair_system": hub_state["engineering"]["repair_system"],
        "scrap": hub_state["resources"]["scrap"],
    }


@app.post(
    "/advance-cycle", response_model=CycleAdvanceResponse
)  # post endpoint for advancing cycle
def advance_cycle(request: CycleAdvanceRequest):
    # simulate resource changes for the next cycle
    supply = {"food": 0.0, "water": 0.0, "power": 0, "scrap": 0}
    consumption = get_consumption(request.action)
    # Check equipment repair status at the start of the cycle
    pump_under_repair = (
        hub_state["engineering"]["status"] == "repairing"
        and hub_state["engineering"]["repair_system"] == "pump"
    )
    generator_under_repair = (
        hub_state["engineering"]["status"] == "repairing"
        and hub_state["engineering"]["repair_system"] == "generator"
    )
    farm_breaker_under_repair = (
        hub_state["engineering"]["status"] == "repairing"
        and hub_state["engineering"]["repair_system"] == "farm_breaker"
    )
    update_repair_status()
    power_degradation = 0.0
    pump_degradation = 0.0
    if not generator_under_repair:
        power_degradation = get_generator_degradation()

    generator_incident = None
    # check if generator is eligible for an incident
    if not generator_under_repair and power_system_operational():
        generator_incident = get_equipment_incidents(GENERATOR_INCIDENT_RULES)
        if generator_incident is not None:
            current_condition = hub_state["infrastructure"]["power_system"]["output"]
            requested_damage = generator_incident["damage"]
            new_condition = round(max(0, current_condition - requested_damage), 1)
            hub_state["infrastructure"]["power_system"]["output"] = new_condition
            actual_damage = round(current_condition - new_condition, 1)
            generator_incident["actual_damage"] = actual_damage

    hub_resources["power"] = get_current_power()
    # Bottleneck model: whichever system has lower efficiency limits production.
    if water_system_operational() and not pump_under_repair:
        pump_degradation = get_pump_degradation()

    # check if pump is eligible for an incident
    pump_incident = None
    if not pump_under_repair and water_system_operational():
        pump_incident = get_equipment_incidents(PUMP_INCIDENT_RULES)
        if pump_incident is not None:
            current_condition = hub_state["infrastructure"]["water_system"][
                "pump_condition"
            ]
            requested_damage = pump_incident["damage"]
            new_condition = round(max(0, current_condition - requested_damage), 1)
            hub_state["infrastructure"]["water_system"][
                "pump_condition"
            ] = new_condition
            actual_damage = round(current_condition - new_condition, 1)
            pump_incident["actual_damage"] = actual_damage

    if water_system_operational() and not pump_under_repair:
        supply["water"] = round(
            max(
                0,
                random.uniform(MIN_NORMAL_WATER_PRODUCTION, MAX_NORMAL_WATER_PRODUCTION)
                * min(get_pump_efficiency(), get_production_efficiency()),
            ),
            2,
        )

    # lighting can fail only during an operational farm cycle.
    if (
        farm_system_operational()
        and not pump_under_repair
        and not farm_breaker_under_repair
    ):
        random_failure = random.random()
        if random_failure < FARM_LIGHTS_FAILURE_PROBABILITY:
            hub_state["infrastructure"]["farm"]["lights"] = "offline"

    if (
        farm_system_operational()
        and not pump_under_repair
        and not farm_breaker_under_repair
    ):
        supply["food"] = round(
            max(
                0,
                random.uniform(MIN_NORMAL_FOOD_PRODUCTION, MAX_NORMAL_FOOD_PRODUCTION)
                * min(get_pump_efficiency(), get_production_efficiency()),
            ),
            2,
        )

    # rewards we get
    earned_expedition_reward = {"food": 0, "water": 0, "power": 0, "scrap": 0}
    expedition_event = None
    expedition_collected = None

    hub_resources["cycle"] += 1
    # min inside max - ensures the value stays within 0 and the storage capacity
    hub_resources["food"] = round(
        max(
            0,
            min(
                FOOD_STORAGE_CAPACITY,
                hub_resources["food"] + supply["food"] - consumption["food"],
            ),
        ),
        2,
    )
    hub_resources["water"] = round(
        max(
            0,
            min(
                WATER_TANK_CAPACITY,
                hub_resources["water"] + supply["water"] - consumption["water"],
            ),
        ),
        2,
    )
    hub_resources["power"] = max(
        0, hub_resources["power"] + supply["power"] - consumption["power"]
    )
    hub_resources["scrap"] = max(
        0, hub_resources["scrap"] + supply["scrap"] - consumption["scrap"]
    )

    expedition = hub_state["expedition"]
    if expedition["status"] != "idle":
        expedition["cycle_remaining"] -= 1
        if expedition["status"] == "outbound":
            expedition["status"] = "gathering"
            # Generate and store the collected expedition rewards.
            expedition["collected_rewards"] = get_expedition_reward(
                expedition["location"]
            )
        elif expedition["status"] == "gathering":
            expedition["status"] = "returning"
            expedition_event = get_expedition_event(expedition["location"])
            rewards_before_event = expedition["collected_rewards"].copy()
            expedition_collected = rewards_before_event.copy()
            expedition["collected_rewards"] = apply_expedition_event(
                expedition["location"],
                expedition["collected_rewards"],
                expedition_event,
            )
            if expedition_event is not None:
                if (
                    expedition_event.get("total_loss", False)
                    or "reward_modifier" in expedition_event
                ):
                    resource = expedition_event["resource"]
                    actual_impact = (
                        expedition["collected_rewards"][resource]
                        - rewards_before_event[resource]
                    )
                    expedition_event["reward_modifier"] = actual_impact
                if "delay_cycles" in expedition_event:
                    expedition["cycle_remaining"] += expedition_event["delay_cycles"]
            expedition["selected_event"] = expedition_event
        elif expedition["status"] == "returning" and expedition["cycle_remaining"] <= 0:

            # remember the location before resetting it
            returned_location = expedition["location"]
            # Generate a reward if the saved expedition has no stored reward.
            rewards = expedition.get("collected_rewards")
            if rewards is None:
                rewards = get_expedition_reward(returned_location)
            # Store resource balances before expedition settlement.
            resource_before_reward = hub_resources.copy()

            hub_resources["food"] = min(
                FOOD_STORAGE_CAPACITY, hub_resources["food"] + rewards["food"]
            )
            hub_resources["water"] = min(
                WATER_TANK_CAPACITY, hub_resources["water"] + rewards["water"]
            )
            hub_resources["power"] += rewards["power"]
            hub_resources["scrap"] += rewards["scrap"]
            # Calculate the net gain from the expedition.
            net_reward = {
                "food": round(
                    hub_resources["food"] - resource_before_reward["food"], 2
                ),
                "water": round(
                    hub_resources["water"] - resource_before_reward["water"], 2
                ),
                "power": round(
                    hub_resources["power"] - resource_before_reward["power"], 2
                ),
                "scrap": hub_resources["scrap"] - resource_before_reward["scrap"],
            }
            earned_expedition_reward = net_reward

            expedition["status"] = "idle"
            expedition["location"] = None
            expedition["cycle_remaining"] = 0
            expedition["collected_rewards"] = None
            expedition["selected_event"] = None

    hub_state["resources"] = hub_resources
    save_hub_state(hub_state)
    return {
        "action": request.action,
        "resources": hub_resources,
        "supply": supply,
        "consumption": consumption,
        "power_degradation": power_degradation,
        "pump_degradation": pump_degradation,
        "generator_incident": generator_incident,
        "pump_incident": pump_incident,
        "expedition": {
            "status": expedition["status"],
            "location": expedition["location"],
            "cycle_remaining": expedition["cycle_remaining"],
        },
        "expedition_reward": earned_expedition_reward,
        "expedition_collected": expedition_collected,
        "expedition_event": expedition_event,
        "infrastructure": get_infrastructure(),
        "engineering": get_engineering_status(),
    }
