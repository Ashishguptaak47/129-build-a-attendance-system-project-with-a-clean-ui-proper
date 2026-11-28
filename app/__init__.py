import os
from flask import Flask
from app.database import init_db, seed_demo_data

def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    
    # Default configuration
    db_path = os.path.join(app.instance_path, 'attendance.db')
    app.config.from_mapping(
        SECRET_KEY=os.environ.get('SECRET_KEY', 'attendx-secret-key-prod-change-me'),
        DATABASE=db_path,
    )

    if test_config:
        app.config.update(test_config)

    # Ensure the instance folder exists
    try:
        os.makedirs(app.instance_path, exist_ok=True)
    except OSError:
        pass

    # Initialize database
    init_db(app.config['DATABASE'])
    seed_demo_data(app.config['DATABASE'])

    # Register routes blueprint
    from app.routes import bp
    app.register_blueprint(bp)

    return app
