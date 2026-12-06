"""Kayıtlı bitkiler için REST CRUD endpointleri."""

import sqlite3

from flask import Blueprint, current_app, jsonify, request

try:
    from ..database import (
        delete_plant,
        get_plant,
        get_plants,
        save_plant,
        update_plant,
    )
except ImportError:
    from database import (
        delete_plant,
        get_plant,
        get_plants,
        save_plant,
        update_plant,
    )


plants_bp = Blueprint("plants", __name__)


def _error_response(message, code, status_code):
    return jsonify({"error": {"code": code, "message": message}}), status_code


def _json_object():
    data = request.get_json(silent=True)
    if not request.is_json or not isinstance(data, dict):
        raise ValueError("İstek gövdesi geçerli bir JSON nesnesi olmalıdır.")
    return data


def _database_error(error):
    current_app.logger.exception("Bitki veritabanı işlemi başarısız oldu: %s", error)
    return _error_response(
        "Veritabanı işlemi tamamlanamadı.",
        "database_error",
        500,
    )


@plants_bp.post("/api/plants")
def create_plant():
    try:
        plant_id = save_plant(_json_object())
        return jsonify(get_plant(plant_id)), 201
    except ValueError as error:
        return _error_response(str(error), "invalid_plant_data", 400)
    except sqlite3.Error as error:
        return _database_error(error)


@plants_bp.get("/api/plants")
def list_plants():
    try:
        return jsonify(get_plants()), 200
    except sqlite3.Error as error:
        return _database_error(error)


@plants_bp.get("/api/plants/<int:plant_id>")
def plant_detail(plant_id):
    try:
        plant = get_plant(plant_id)
    except sqlite3.Error as error:
        return _database_error(error)
    if plant is None:
        return _error_response("Bitki bulunamadı.", "plant_not_found", 404)
    return jsonify(plant), 200


@plants_bp.patch("/api/plants/<int:plant_id>")
def change_plant_nickname(plant_id):
    try:
        data = _json_object()
        if set(data) != {"nickname"}:
            raise ValueError("Yalnızca nickname alanı güncellenebilir.")
        if not update_plant(plant_id, data["nickname"]):
            return _error_response("Bitki bulunamadı.", "plant_not_found", 404)
        return jsonify(get_plant(plant_id)), 200
    except ValueError as error:
        return _error_response(str(error), "invalid_plant_data", 400)
    except sqlite3.Error as error:
        return _database_error(error)


@plants_bp.delete("/api/plants/<int:plant_id>")
def remove_plant(plant_id):
    try:
        if not delete_plant(plant_id):
            return _error_response("Bitki bulunamadı.", "plant_not_found", 404)
        return "", 204
    except sqlite3.Error as error:
        return _database_error(error)


def register_plant_routes(app):
    app.register_blueprint(plants_bp)
