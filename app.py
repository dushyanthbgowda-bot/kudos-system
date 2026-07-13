import os
from datetime import datetime, timedelta, timezone

from flask import Flask, jsonify, redirect, render_template, request, url_for
from flask_login import LoginManager, UserMixin, current_user, login_required, login_user, logout_user
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
login_manager = LoginManager()


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    is_admin = db.Column(db.Boolean, nullable=False, default=False)


class Kudos(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    recipient_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    message = db.Column(db.String(500), nullable=False)
    is_visible = db.Column(db.Boolean, nullable=False, default=True, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), index=True)
    moderated_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    moderated_at = db.Column(db.DateTime(timezone=True), nullable=True)
    reason_for_moderation = db.Column(db.String(500), nullable=True)

    sender = db.relationship("User", foreign_keys=[sender_id])
    recipient = db.relationship("User", foreign_keys=[recipient_id])
    moderator = db.relationship("User", foreign_keys=[moderated_by])

    def to_dict(self):
        return {
            "id": self.id,
            "sender": {"id": self.sender.id, "name": self.sender.name},
            "recipient": {"id": self.recipient.id, "name": self.recipient.name},
            "message": self.message,
            "created_at": self.created_at.isoformat(),
            "is_visible": self.is_visible,
        }


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-me"),
        SQLALCHEMY_DATABASE_URI=os.environ.get("DATABASE_URL", "sqlite:///kudos.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "login"

    @app.get("/")
    @login_required
    def dashboard():
        return render_template("dashboard.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        users = db.session.execute(db.select(User).order_by(User.name)).scalars().all()
        if request.method == "POST":
            user = db.session.get(User, request.form.get("user_id", type=int))
            if not user:
                return render_template("login.html", users=users, error="Select a valid user."), 400
            login_user(user)
            return redirect(url_for("dashboard"))
        return render_template("login.html", users=users)

    @app.post("/logout")
    @login_required
    def logout():
        logout_user()
        return redirect(url_for("login"))

    @app.get("/api/users")
    @login_required
    def users_api():
        users = db.session.execute(
            db.select(User).where(User.id != current_user.id).order_by(User.name)
        ).scalars().all()
        return jsonify([{"id": user.id, "name": user.name} for user in users])

    @app.post("/api/kudos")
    @login_required
    def create_kudos():
        data = request.get_json(silent=True) or {}
        recipient_id = data.get("recipient_id")
        message = str(data.get("message", "")).strip()

        if not isinstance(recipient_id, int):
            return jsonify(error="A valid recipient is required."), 400
        if recipient_id == current_user.id:
            return jsonify(error="You cannot give kudos to yourself."), 400
        recipient = db.session.get(User, recipient_id)
        if not recipient:
            return jsonify(error="Recipient not found."), 404
        if not 1 <= len(message) <= 500:
            return jsonify(error="Message must be between 1 and 500 characters."), 400

        cutoff = datetime.now(timezone.utc) - timedelta(seconds=30)
        duplicate = db.session.execute(
            db.select(Kudos).where(
                Kudos.sender_id == current_user.id,
                Kudos.recipient_id == recipient_id,
                Kudos.message == message,
                Kudos.created_at >= cutoff,
            )
        ).scalar_one_or_none()
        if duplicate:
            return jsonify(error="Duplicate kudos submitted too quickly."), 400

        kudos = Kudos(sender_id=current_user.id, recipient_id=recipient_id, message=message)
        db.session.add(kudos)
        db.session.commit()
        return jsonify(kudos.to_dict()), 201

    @app.get("/api/kudos")
    @login_required
    def kudos_feed():
        page = max(request.args.get("page", 1, type=int), 1)
        per_page = min(max(request.args.get("per_page", 10, type=int), 1), 50)
        pagination = db.paginate(
            db.select(Kudos).where(Kudos.is_visible.is_(True)).order_by(Kudos.created_at.desc()),
            page=page,
            per_page=per_page,
            error_out=False,
        )
        return jsonify(
            items=[item.to_dict() for item in pagination.items],
            page=page,
            pages=pagination.pages,
            total=pagination.total,
        )

    def require_admin():
        return current_user.is_authenticated and current_user.is_admin

    @app.patch("/api/admin/kudos/<int:kudos_id>/visibility")
    @login_required
    def moderate_kudos(kudos_id):
        if not require_admin():
            return jsonify(error="Administrator access required."), 403
        kudos = db.session.get(Kudos, kudos_id)
        if not kudos:
            return jsonify(error="Kudos not found."), 404
        data = request.get_json(silent=True) or {}
        visible = data.get("is_visible")
        reason = str(data.get("reason", "")).strip()
        if not isinstance(visible, bool):
            return jsonify(error="is_visible must be a boolean."), 400
        if not visible and not reason:
            return jsonify(error="A moderation reason is required when hiding kudos."), 400

        kudos.is_visible = visible
        kudos.moderated_by = current_user.id
        kudos.moderated_at = datetime.now(timezone.utc)
        kudos.reason_for_moderation = reason or None
        db.session.commit()
        return jsonify(kudos.to_dict())

    @app.delete("/api/admin/kudos/<int:kudos_id>")
    @login_required
    def delete_kudos(kudos_id):
        if not require_admin():
            return jsonify(error="Administrator access required."), 403
        kudos = db.session.get(Kudos, kudos_id)
        if not kudos:
            return jsonify(error="Kudos not found."), 404
        db.session.delete(kudos)
        db.session.commit()
        return "", 204

    with app.app_context():
        db.create_all()
        if not db.session.execute(db.select(User)).first():
            db.session.add_all([
                User(name="Alex Morgan", email="alex@datacom.internal", is_admin=True),
                User(name="Priya Shah", email="priya@datacom.internal"),
                User(name="Jordan Lee", email="jordan@datacom.internal"),
            ])
            db.session.commit()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
