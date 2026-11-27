import json
import os
import secrets
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, send_file, session, url_for

from app.services import files, launcher, system

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "http://127.0.0.1:8080"


def create_app(config_path=None):
    app = Flask(__name__)
    app.secret_key = secrets.token_bytes(32)
    app.config.update(SESSION_COOKIE_SAMESITE="Strict", MAX_CONTENT_LENGTH=4096)
    path = Path(config_path or ROOT / "config/scio.json")
    if config_path is None and not path.exists():
        path = ROOT / "config/scio.example.json"
    directory = json.loads(path.read_text(encoding="utf-8"))["shared_directory"]
    if not Path(directory).is_absolute() and not (os.name == "nt" and directory == "/home/ali/compartido"):
        raise ValueError("shared_directory debe ser una ruta absoluta")
    app.config["SHARED_DIRECTORY"] = Path(directory)

    @app.before_request
    def validate_request():
        if request.host != "127.0.0.1:8080":
            abort(400)
        origin = request.headers.get("Origin")
        if origin is not None and origin != ORIGIN:
            abort(403)
        if request.method == "POST":
            token = session.get("csrf")
            submitted = request.form.get("csrf", "")
            if origin != ORIGIN or not token or not secrets.compare_digest(token.encode("ascii"), submitted.encode("utf-8")):
                abort(403)

    @app.after_request
    def security_headers(response):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.context_processor
    def context():
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(32)
        return {"csrf": session["csrf"], "launch_message": session.pop("launch_message", None),
                "launch_section": session.pop("launch_section", None)}

    @app.get("/archivos")
    @app.get("/")
    def home():
        path = request.args.get("ruta", "")
        shared = app.config["SHARED_DIRECTORY"]
        try:
            entries = files.listing(shared, path)
        except (ValueError, OSError):
            if path:
                abort(404)
            entries = None
        availability = {key: launcher.unavailable(key, shared) for key in launcher.ACTIONS}
        return render_template("home.html", data=system.snapshot(detail=True),
                               entries=entries, path=path, parent=path.rpartition("/")[0],
                               actions=launcher.ACTIONS, availability=availability, links=launcher.LINKS,
                               services=system.UNITS)

    @app.get("/salud")
    def health():
        return {"service": "scio"}

    @app.get("/sistema")
    def system_page():
        return redirect(url_for("home", _anchor="sistema"))

    @app.get("/asistente")
    def assistant_page():
        return redirect(url_for("home", _anchor="asistente"))

    @app.get("/lanzador")
    def launcher_page():
        return redirect(url_for("home", _anchor="acciones"))

    @app.post("/lanzar/<action>")
    def launch(action):
        if action not in launcher.ACTIONS:
            abort(404)
        if "path" in request.form:
            abort(400)
        session["launch_message"] = (
            launcher.launch(action, app.config["SHARED_DIRECTORY"]) or "Se solicitó la apertura en Dorsett."
        )
        section = "archivos" if action == "samba" and request.form.get("return_to") == "files" else "acciones"
        session["launch_section"] = section
        return redirect(url_for("home", _anchor=section), code=303)

    @app.get("/descarga")
    def download():
        path = request.args.get("ruta", "")
        try:
            with files.opened(app.config["SHARED_DIRECTORY"], path, directory=False) as stream:
                attachment = os.fdopen(os.dup(stream.fileno()), "rb")
        except (ValueError, OSError):
            abort(404)
        try:
            response = send_file(attachment, mimetype="application/octet-stream", as_attachment=True,
                                 download_name=path.rsplit("/", 1)[-1], conditional=False)
            response.content_length = os.fstat(attachment.fileno()).st_size
            return response
        except Exception:
            attachment.close()
            raise

    return app


def main():
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        raise SystemExit("Ejecuta Scio con tu usuario gráfico, sin root.")
    from waitress import serve
    serve(create_app(), host="127.0.0.1", port=8080, clear_untrusted_proxy_headers=True)


if __name__ == "__main__":
    main()


