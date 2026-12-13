from flask import Blueprint
from flask_jwt_extended import jwt_required

from backend.services.simulation_service import SimulationService
from backend.utils.responses import success_response

simulation_bp = Blueprint("simulation", __name__)


@simulation_bp.post("/start")
@jwt_required()
def start():
    return success_response(data=SimulationService.start(), message="Simulation batch processed.")


@simulation_bp.post("/pause")
@jwt_required()
def pause():
    return success_response(data=SimulationService.pause(), message="Simulation paused.")


@simulation_bp.post("/stop")
@jwt_required()
def stop():
    return success_response(data=SimulationService.stop(), message="Simulation stopped.")


@simulation_bp.post("/reset")
@jwt_required()
def reset():
    return success_response(data=SimulationService.reset(), message="Simulation reset.")


@simulation_bp.get("/status")
@jwt_required()
def status():
    return success_response(data=SimulationService.status())
