from flask import Flask
from auth import auth_bp
from dashboard import dashboard_bp

app = Flask(__name__)
app.secret_key = "replace_with_secure_key_later"

app.register_blueprint(auth_bp)
app.register_blueprint(dashboard_bp)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
