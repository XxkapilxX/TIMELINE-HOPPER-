"""Flask backend API for the Browser History and Tab Cycle Engine."""

from flask import Flask, jsonify, render_template, request

from engine.browser_engine import BrowserEngine


def create_app() -> Flask:
    """Create and configure the Flask application with an in-memory BrowserEngine."""
    app = Flask(__name__)
    app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0
    engine = BrowserEngine()

    @app.after_request
    def disable_stale_cache(response):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        return response

    def _get_json_object() -> tuple[dict | None, tuple | None]:
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            error_payload = {
                "success": False,
                "message": "Invalid API request: body must be a JSON object.",
                "validation": engine.validate_now(),
                "state": engine.get_state(),
            }
            return None, (jsonify(error_payload), 400)
        return data, None

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/state")
    def get_state():
        state = engine.get_state()
        return jsonify({
            **state,
            "validation": engine.get_latest_validation(),
        }), 200

    @app.post("/api/visit")
    def visit_url():
        data, err_resp = _get_json_object()
        if err_resp is not None:
            return err_resp

        if "url" not in data:
            result = engine.visit("")
            return jsonify(result), 400

        result = engine.visit(data["url"])
        status_code = 200 if result["success"] else 400
        return jsonify(result), status_code

    @app.post("/api/back")
    def go_back():
        result = engine.back()
        status_code = 200 if result["success"] else 400
        return jsonify(result), status_code

    @app.post("/api/forward")
    def go_forward():
        result = engine.forward()
        status_code = 200 if result["success"] else 400
        return jsonify(result), status_code

    @app.post("/api/reload")
    def reload_page():
        result = engine.reload()
        status_code = 200 if result["success"] else 400
        return jsonify(result), status_code

    @app.post("/api/tabs")
    def open_tab():
        result = engine.open_tab()
        return jsonify(result), 201

    @app.post("/api/tabs/switch")
    def switch_tab():
        data, err_resp = _get_json_object()
        if err_resp is not None:
            return err_resp

        result = engine.switch_tab(data.get("tab_id"))
        status_code = 200 if result["success"] else 400
        return jsonify(result), status_code

    @app.get("/api/logs")
    def get_logs():
        logs = engine.get_logs()
        return jsonify({"logs": logs, "count": len(logs)}), 200

    @app.get("/api/history")
    def get_history():
        raw_tab_id = request.args.get("tab_id")
        if raw_tab_id is not None:
            try:
                tab_id = int(raw_tab_id)
            except ValueError:
                return jsonify({"success": False, "message": f"Invalid tab_id query parameter: '{raw_tab_id}'."}), 400
            return jsonify(engine.get_history(tab_id=tab_id)), 200
        return jsonify(engine.get_history()), 200

    @app.get("/api/validate")
    def get_validation():
        return jsonify(engine.validate_now()), 200

    @app.errorhandler(404)
    def handle_not_found(_error):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "message": f"API endpoint '{request.path}' not found."}), 404
        return "Page not found.", 404

    @app.errorhandler(405)
    def handle_method_not_allowed(_error):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "message": f"Method {request.method} not allowed for '{request.path}'."}), 405
        return "Method not allowed.", 405

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
