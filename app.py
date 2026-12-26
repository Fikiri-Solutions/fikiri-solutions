#!/usr/bin/env python3
"""
Fikiri Solutions - Production-Ready Flask Application
Enterprise-grade modular architecture with comprehensive monitoring
"""

# Gevent monkey-patching must happen before anything imports ssl/socket/threading.
# Production goes through wsgi.py which patches first; this block is a safety net
# in case Render's dashboard Start Command still references `app:wsgi_app` directly
# (see AGENTS.md - "Gunicorn on Render"). Without it, every HTTPS call (Google OAuth,
# Stripe, etc.) blows up with "RecursionError: maximum recursion depth exceeded"
# inside ssl.SSLSocket.read because flask/requests cache pre-patched primitives.
import os as _bootstrap_os  # noqa: E402

if (
    _bootstrap_os.getenv("SOCKETIO_ASYNC_MODE", "").strip().lower() == "gevent"
    and _bootstrap_os.getenv("FIKIRI_SKIP_GEVENT_PATCH", "").lower() not in {"1", "true", "yes"}
):
    try:
        from gevent import monkey as _gevent_monkey

        if not _gevent_monkey.is_module_patched("socket"):
            _gevent_monkey.patch_all()
    except ImportError:
        pass

import json
import os
import time
import uuid
import logging
import threading
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_cors import CORS

# Environment file loading for local development
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv not available - using system environment variables

try:
    from supabase import create_client, Client
except ImportError:
    create_client = None
    Client = None

from config import IS_PRODUCTION

# Ensure logging directories exist
os.makedirs("logs", exist_ok=True)
os.makedirs("data", exist_ok=True)

# Centralized Logger Configuration
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("logs/app.log", mode='a', encoding='utf-8')
    ]
)

logger = logging.getLogger(__name__)


def _create_supabase_client():
    """Create a Supabase client when env vars and dependency are available."""
    if not create_client:
        logger.info("Supabase package is not available; skipping Supabase client setup")
        return None

    supabase_url = os.environ.get("SUPABASE_URL")
    supabase_key = os.environ.get("SUPABASE_KEY")
    if not supabase_url or not supabase_key:
        logger.info("SUPABASE_URL/SUPABASE_KEY not configured; skipping Supabase client setup")
        return None

    try:
        return create_client(supabase_url, supabase_key)
    except Exception as exc:
        logger.warning("Failed to initialize Supabase client: %s", exc)
        return None


supabase_client = _create_supabase_client()

# Environment Mode Validation
if os.getenv("FLASK_ENV") not in ["production", "development", "staging"]:
    logger.warning(f"⚠️ Invalid FLASK_ENV value: {os.getenv('FLASK_ENV')}")

# Safe Startup Logging
logger.info("Starting Fikiri API environment: %s", os.getenv("FLASK_ENV", "production"))

# Core imports
from core.flask_secret import resolve_flask_secret_key
from core.config import get_config
from email_automation.parser import MinimalEmailParser
from integrations.gmail.utils import MinimalGmailService
from email_automation.actions import MinimalEmailActions
from email_automation.ai_assistant import MinimalAIEmailAssistant
from core.ml_scoring import MinimalMLScoring
from core.vector_search import MinimalVectorSearch
from core.feature_flags import get_feature_flags
from email_automation.service_manager import EmailServiceManager

# Enhanced services
from core.jwt_auth import get_jwt_manager
from core.secure_sessions import secure_session_manager, init_secure_sessions
from core.idempotency_manager import idempotency_manager
from core.rate_limiter import enhanced_rate_limiter
from core.redis_sessions import init_flask_sessions
from core.security import init_security, resolve_flask_limiter_storage_uri

# Optional Flask-Limiter for health check exemptions (single instance, init_app in setup_routes)
try:
    from flask_limiter import Limiter
    from flask_limiter.util import get_remote_address
    LIMITER_AVAILABLE = True
    _app_limiter = Limiter(
        key_func=get_remote_address,
        storage_uri=resolve_flask_limiter_storage_uri(),
        default_limits=[
            os.getenv("APP_RATE_LIMIT_PER_HOUR", "1000 per hour"),
            os.getenv("APP_RATE_LIMIT_PER_MINUTE", "100 per minute"),
        ],
    )
except ImportError:
    LIMITER_AVAILABLE = False
    Limiter = None
    _app_limiter = None
from services.business_operations import create_business_blueprint

# Blueprint imports
from core.app_onboarding import bp as onboarding_bp
from core.billing_api import billing_bp
from core.webhook_api import webhook_bp
from crm.completion_api import crm_bp
from core.docs_forms_api import docs_forms_bp
from core.migration_api import migration_bp
from core.chatbot_smart_faq_api import chatbot_bp
from core.public_chatbot_api import public_chatbot_bp
from core.ai_analysis_api import ai_analysis_bp
from core.workflow_templates_api import workflow_templates_bp
from core.contact_api import contact_bp
from analytics.monitoring_api import monitoring_dashboard_bp
from core.ai_chat_api import ai_bp
from analytics.dashboard_api import (
    dashboard_bp,
    get_industry_pricing,
    get_industry_prompts,
    get_industry_usage,
)
from analytics.service_usage_api import service_usage_bp

# Dev test routes (development only)
if os.getenv('FLASK_ENV') == 'development':
    from core.dev_test_routes import dev_tests_bp

# OAuth blueprint (conditional import)
try:
    from core.app_oauth import oauth
except ImportError:
    logger.warning("OAuth blueprint not available")
    oauth = None

# Route blueprints (extracted modules)
from routes import (
    ai_assistant_demo_bp,
    auth_bp,
    business_bp,
    jobs_bp,
    expert_bp,
    kpi_bp,
    monitoring_bp,
    test_bp,
    user_bp,
)
from routes.integrations import integrations_bp
from routes.auth_sso import sso_bp
from routes.appointments import appointments_bp
from routes.google_risc import google_risc_bp
from routes.email_triage import email_triage_bp
from routes.site_chatbot_api import site_chatbot_bp
from routes.admin_site_chat_api import admin_site_chat_bp
from routes.admin_platform_api import admin_platform_bp
from routes.internal_automation_api import internal_automation_bp
from routes.product_analytics_api import product_analytics_bp
from routes.site_marketing_events_api import site_marketing_events_bp

# Global services dictionary
services = {}
_startup_state = {
    "services_ready": False,
    "services_error": None,
    "services_started_at": None,
    "services_finished_at": None,
}


def _cors_default_base_origins():
    """Align with core/security.py: prod deploys only need public origins; dev adds localhost."""
    prod = [
        "https://fikirisolutions.com",
        "https://www.fikirisolutions.com",
        "https://fikirisolutions.onrender.com",
        "https://fikirisolutions.vercel.app",
        "https://fikiri-solutions.vercel.app",
    ]
    dev = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ]
    return prod + dev if not IS_PRODUCTION else prod


def _merge_cors_origins_from_env(base_origins):
    """
    Append origins from CORS_ORIGINS (comma-separated).

    app.py previously ignored this env var; core/security.py only reads it when CORS
    is not already configured. Render and local .env often list Vercel / preview URLs
    here — those must be merged or production browsers see missing Access-Control-Allow-Origin.
    """
    raw = os.getenv("CORS_ORIGINS", "")
    if not raw.strip():
        return list(base_origins)
    merged = list(base_origins)
    for part in raw.split(","):
        origin = part.strip()
        if origin and origin not in merged:
            merged.append(origin)
    return merged


def create_app():
    """Flask Application Factory Pattern with Enhanced Monitoring"""
    app = Flask(__name__)
    env = os.getenv('FLASK_ENV', 'production')
    secret = resolve_flask_secret_key()
    if env in ('production', 'staging') and not secret:
        raise RuntimeError('FLASK_SECRET_KEY or SECRET_KEY is required in production and staging')
    app.secret_key = secret
    app.socketio = None  # Will be initialized in create_app() if available
    
    # 🔧 Database sanity check and initialization
    env = os.getenv('FLASK_ENV', 'production')
    run_startup_checks = env == 'development' or os.getenv('DB_STARTUP_CHECKS') == '1'
    try:
        from core.database_init import init_database, check_database_health
        from core.database_optimization import db_optimizer
        
        logger.info("Running init_database() ...")
        if init_database():
            logger.info("Database initialized.")
        else:
            logger.warning("Database initialization failed")
        if run_startup_checks:
            logger.info("Checking database connectivity...")
            try:
                logger.info("Database path: %s", db_optimizer.db_path)
                if getattr(db_optimizer, "db_type", None) == "postgresql":
                    result = db_optimizer.execute_query(
                        """
                        SELECT table_name AS name FROM information_schema.tables
                        WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
                        ORDER BY table_name
                        """
                    )
                else:
                    result = db_optimizer.execute_query(
                        "SELECT name FROM pragma_table_list WHERE type='table'"
                    )
                rows = result or []
                names = []
                for r in rows:
                    if isinstance(r, dict):
                        names.append(r.get("name") or r.get("table_name"))
                    else:
                        names.append(r[0])
                logger.info("Existing tables: %s", [n for n in names if n])
            except Exception as e:
                logger.error("Database connection failed: %s", e)
            logger.info("Running database health check ...")
            if check_database_health():
                logger.info("Health check completed.")
            else:
                logger.warning("Health check failed")
    except Exception as e:
        logger.error("Database startup error: %s", e)
    
    # Enhanced CORS configuration for cookie-based auth
    # Allow both local development ports (3000 for Next.js, 5173/5174 for Vite)
    # Vercel default hostnames (hyphen vs no-hyphen) — also merge CORS_ORIGINS from env
    cors_origins = _merge_cors_origins_from_env(_cors_default_base_origins())

    # Private LAN origins when Vite uses --host 0.0.0.0 (e.g. http://10.0.0.148:5174).
    # Flask-CORS matches these regexes; OPTIONS preflight is handled separately in handle_preflight.
    _dev_private_lan_origin_patterns = [
        r"^http://10\.\d{1,3}\.\d{1,3}\.\d{1,3}(:\d+)?$",
        r"^http://192\.168\.\d{1,3}\.\d{1,3}(:\d+)?$",
        r"^http://172\.(1[6-9]|2\d|3[0-1])\.\d{1,3}\.\d{1,3}(:\d+)?$",
    ]

    def get_cors_origins():
        # Cannot use '*' with supports_credentials=True; extend allowlist in dev only.
        if os.getenv("FLASK_ENV") == "development":
            return list(cors_origins) + _dev_private_lan_origin_patterns
        return cors_origins

    CORS(app, 
         resources={r"/api/*": {"origins": get_cors_origins()}},
         methods=['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS', 'PATCH', 'HEAD'],
         allow_headers=['Content-Type', 'Authorization', 'X-Requested-With', 'X-CSRFToken', 'Accept', 'Cache-Control', 'Pragma', 'x-cache-version', 'x-deployment-timestamp', 'expires', 'x-correlation-id'],
         supports_credentials=True,
         max_age=3600,
         vary_header=True,
         automatic_options=True  # Automatically handle OPTIONS requests
    )
    # Mark CORS as configured to prevent init_security from overriding it
    app._cors_configured = True
    
    # Add explicit OPTIONS handler for CORS preflight in development
    @app.before_request
    def handle_preflight():
        if request.method == "OPTIONS":
            origin = request.headers.get('Origin')
            # In development, allow any localhost or local network origin
            if os.getenv('FLASK_ENV') == 'development' and origin:
                if (origin.startswith('http://localhost') or 
                    origin.startswith('http://127.0.0.1') or
                    origin.startswith('http://10.') or
                    origin.startswith('http://192.168.') or
                    origin.startswith('http://172.')):
                    response = jsonify({})
                    response.headers.add("Access-Control-Allow-Origin", origin)
                    response.headers.add("Access-Control-Allow-Headers", "Content-Type,Authorization,X-Requested-With,X-CSRFToken,Accept,Cache-Control,Pragma,x-cache-version,x-deployment-timestamp,expires,x-correlation-id")
                    response.headers.add("Access-Control-Allow-Methods", "GET,POST,PUT,DELETE,OPTIONS,PATCH,HEAD")
                    response.headers.add("Access-Control-Allow-Credentials", "true")
                    response.headers.add("Access-Control-Max-Age", "3600")
                    return response
    
    # Setup request logging
    setup_request_logging(app)
    
    # Setup error handlers
    setup_error_handlers(app)
    
    # Setup routes
    setup_routes(app)

    # Register request middleware before service initialization can be deferred.
    register_request_middleware(app)
    
    # Initialize SocketIO for real-time updates (optional, non-blocking)
    # Gunicorn + threading does not support WebSocket upgrade; use gevent worker + async_mode
    # Render: SOCKETIO_ASYNC_MODE=gevent and gunicorn -k geventwebsocket.gunicorn.workers.GeventWebSocketWorker
    app.socketio = None
    try:
        from flask_socketio import SocketIO

        def _socketio_async_mode() -> str:
            if os.getenv('FLASK_ENV') == 'test':
                return 'threading'
            override = (os.getenv('SOCKETIO_ASYNC_MODE') or '').strip().lower()
            if override in ('threading', 'eventlet', 'gevent'):
                return override
            return 'threading'

        socketio_async_mode = _socketio_async_mode()
        if socketio_async_mode == 'eventlet':
            try:
                import eventlet  # noqa: F401
            except ImportError:
                logger.warning("eventlet not installed; SocketIO using threading (WebSockets may fail behind Gunicorn)")
                socketio_async_mode = 'threading'
        elif socketio_async_mode == 'gevent':
            try:
                import gevent  # noqa: F401
                import geventwebsocket  # noqa: F401
            except ImportError:
                logger.warning(
                    "gevent/gevent-websocket not installed; SocketIO using threading "
                    "(WebSockets may fail behind Gunicorn)"
                )
                socketio_async_mode = 'threading'
        
        # SocketIO origin validation function
        def validate_socketio_origin(origin):
            """Validate SocketIO origin, allowing local network IPs in development"""
            if not origin:
                return False
            # Production origins
            if origin in cors_origins:
                return True
            # In development, allow localhost and local network IPs
            if os.getenv('FLASK_ENV') == 'development':
                if (origin.startswith('http://localhost') or 
                    origin.startswith('http://127.0.0.1') or
                    origin.startswith('http://10.') or
                    origin.startswith('http://192.168.') or
                    origin.startswith('http://172.')):
                    return True
            return False
        
        # SocketIO with dynamic origin validation (callable function)
        socketio = SocketIO(
            app, 
            cors_allowed_origins=validate_socketio_origin,
            async_mode=socketio_async_mode,
            logger=False, 
            engineio_logger=False
        )
        
        app.socketio = socketio
        setup_socketio_handlers(socketio)
        logger.info("✅ SocketIO initialized with secure CORS (supports local network IPs in development)")
    except ImportError:
        logger.info("ℹ️ SocketIO not installed, skipping WebSocket support")
        app.socketio = None
    except Exception as e:
        logger.warning(f"⚠️ SocketIO initialization failed: {e}, continuing without WebSocket support")
        app.socketio = None

    # When SocketIO is not available, handle /socket.io/ explicitly to avoid
    # Werkzeug "write() before start_response" when frontend attempts WebSocket.
    if app.socketio is None:
        @app.route('/socket.io/', defaults={'path': ''})
        @app.route('/socket.io/<path:path>')
        def socketio_unavailable(path=''):
            return jsonify({
                'error': 'WebSocket support not available',
                'code': 'SOCKETIO_UNAVAILABLE'
            }), 503
    
    # Register routes immediately so health probes do not wait on heavy init.
    register_blueprints(app)

    def _run_service_init():
        _startup_state["services_started_at"] = time.time()
        try:
            ok = initialize_services(app)
            _startup_state["services_ready"] = bool(ok)
            if not ok:
                _startup_state["services_error"] = "initialize_services returned False"
        except Exception as e:
            _startup_state["services_ready"] = False
            _startup_state["services_error"] = str(e)
            logger.exception("❌ Deferred service initialization crashed: %s", e)
        finally:
            _startup_state["services_finished_at"] = time.time()

    env = os.getenv('FLASK_ENV', 'production')
    defer_services = (
        os.getenv("DEFER_STARTUP_SERVICES", "1" if env == "production" else "0").strip().lower()
        in ("1", "true", "yes")
    )
    if defer_services:
        logger.info("⚡ Deferring service initialization to background thread")
        threading.Thread(
            target=_run_service_init,
            name="startup-services-init",
            daemon=True,
        ).start()
    else:
        _run_service_init()

    logger.info(f"✅ Flask app created - environment: {env}")
    
    return app

def setup_socketio_handlers(socketio):
    """Simple WebSocket handlers for real-time updates"""
    from flask import request
    from flask_socketio import emit, join_room

    def _socket_dashboard_user_id(data: dict):
        """Resolve subscriber from Bearer token (payload) or secure session cookie only."""
        if isinstance(data, dict):
            token = (data.get("access_token") or data.get("token") or "").strip()
            if token:
                from core.jwt_auth import get_jwt_manager

                payload = get_jwt_manager().verify_access_token(token)
                if isinstance(payload, dict) and not payload.get("error"):
                    raw = payload.get("user_id") if payload.get("user_id") is not None else payload.get("id")
                    if raw is not None:
                        try:
                            uid = int(raw)
                            return uid if uid > 0 else None
                        except (TypeError, ValueError):
                            pass
        try:
            from core.secure_sessions import secure_session_manager

            session_id = request.cookies.get(secure_session_manager.cookie_name)
            if session_id:
                session_data = secure_session_manager.get_session(session_id)
                if session_data:
                    raw = session_data.get("user_id")
                    if raw is not None:
                        try:
                            uid = int(raw)
                            return uid if uid > 0 else None
                        except (TypeError, ValueError):
                            return None
        except Exception:
            pass
        return None
    
    @socketio.on('connect')
    def handle_connect():
        emit('connected', {'status': 'ok'})
    
    @socketio.on('subscribe_dashboard')
    def handle_subscribe(*args):
        """Join per-user room only when identity is proven (never default to user 1)."""
        data = args[0] if args and len(args) > 0 else {}
        if not isinstance(data, dict):
            data = {}
        user_id = _socket_dashboard_user_id(data)
        if not user_id:
            emit(
                "subscribed",
                {
                    "room": None,
                    "authenticated": False,
                    "error": "authentication_required",
                },
            )
            return
        room = f"user:{user_id}"
        join_room(room)
        emit("subscribed", {"room": room, "authenticated": True})


def register_request_middleware(app):
    """
    Register request/response middleware synchronously during app creation.

    These hooks must exist before the first request even when heavy service startup
    is deferred, otherwise cold-start traffic can miss session/JWT fallback, timeout,
    trace, security-header, and monitoring middleware.
    """
    if getattr(app, "_fikiri_request_middleware_registered", False):
        return

    init_flask_sessions(app)
    if callable(init_secure_sessions):
        init_secure_sessions(app)

    try:
        from core.request_timeout import init_request_timeout
        init_request_timeout(app)
        logger.info("✅ Request timeout middleware initialized")
    except Exception as e:
        logger.warning(f"⚠️ Request timeout middleware initialization failed: {e}")

    try:
        from core.trace_context import init_trace_context
        init_trace_context(app)
        logger.info("✅ Trace context middleware initialized")
    except Exception as e:
        logger.warning(f"⚠️ Trace context middleware initialization failed: {e}")

    init_security(app)

    try:
        from core.admin_security import validate_admin_security_config

        validate_admin_security_config()
        logger.info("✅ Admin security configuration validated")
    except RuntimeError:
        raise
    except Exception as e:
        logger.warning("⚠️ Admin security config validation skipped: %s", e)

    from core.monitoring import init_monitoring
    init_monitoring(app)

    app._fikiri_request_middleware_registered = True


def initialize_services(app):
    """Initialize all core services with app reference."""
    global services
    services = services  # satisfy F824: name is assigned (mutated below)
    
    try:
        # Initialize core services
        services['config'] = get_config()
        services['parser'] = MinimalEmailParser()
        services['gmail'] = MinimalGmailService()
        services['actions'] = MinimalEmailActions()
        services['ai_assistant'] = MinimalAIEmailAssistant(api_key=os.getenv("OPENAI_API_KEY"))
        services['ml_scoring'] = MinimalMLScoring(services=services)
        # Lazy-load vector search to avoid mutex contention (will be created on first use)
        # Don't create here - let get_vector_search() handle it
        services['vector_search'] = None  # Will be initialized lazily
        services['feature_flags'] = get_feature_flags()
        services['email_manager'] = EmailServiceManager()

        # JWT manager builds/validates token storage. Request middleware is registered
        # synchronously in create_app() so cold-start requests are authenticated correctly.
        get_jwt_manager()
        
        # ✅ Cleanup scheduler - Start background cleanup jobs
        from core.cleanup_scheduler import cleanup_scheduler
        cleanup_scheduler.start()
        logger.info("✅ Cleanup scheduler started")

        logger.info("✅ All services initialized successfully")
        return True
    except Exception as e:
        logger.exception("❌ Error initializing services: %s", e)
        return False

def setup_request_logging(app):
    """Setup request logging middleware"""
    
    @app.before_request
    def log_request():
        """Log incoming requests"""
        # Skip logging for OPTIONS preflight requests - let CORS handle it
        if request.method == 'OPTIONS':
            return None
        request.start_time = time.time()
    
    @app.after_request
    def log_response(response):
        """Log responses and performance"""
        if hasattr(request, 'start_time'):
            response_time = time.time() - request.start_time
            # Simple logging - no need for multiple logging systems
            logger.debug(f"{request.method} {request.path} - {response.status_code} - {response_time:.3f}s")
        
        return response

def setup_error_handlers(app):
    """Setup error handlers"""
    
    @app.errorhandler(404)
    def not_found(error):
        """Handle 404 errors"""
        return jsonify({
            'success': False,
            'error': 'Endpoint not found',
            'code': 'NOT_FOUND'
        }), 404

    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 errors"""
        logger.error(f"Internal server error: {error}")
        return jsonify({
            'success': False,
            'error': 'Internal server error',
            'code': 'INTERNAL_ERROR'
        }), 500

def setup_routes(app):
    """Setup application routes with consolidated health checks"""
    
    @app.route('/api/test/init-db', methods=['POST'])
    def init_database():
        """Manually initialize database tables"""
        env = (os.getenv("FLASK_ENV") or "").strip().lower()
        if env not in ("development", "test"):
            return jsonify({"success": False, "error": "Not found", "code": "NOT_FOUND"}), 404
        try:
            from core.database_optimization import db_optimizer
            
            # Force database initialization
            db_optimizer._initialize_tables()
            
            return jsonify({
                'success': True,
                'message': 'Database tables initialized successfully',
                'timestamp': datetime.now().isoformat()
            })
        except Exception as e:
            logger.error(f"Database initialization error: {e}")
            return jsonify({
                'success': False,
                'error': f'Database initialization failed: {str(e)}',
                'code': 'DB_INIT_ERROR'
            }), 500

    # Consolidated health check endpoints
    @app.route('/health/summary')
    def health_summary():
        """Simple health check summary (route inventory only in dev/test)."""
        env = (os.getenv("FLASK_ENV") or "production").strip().lower()
        payload = {
            'status': 'running',
            'timestamp': datetime.now().isoformat(),
            'version': '1.0.0',
            'message': 'Fikiri Solutions API',
        }
        if env in ("development", "test"):
            payload['endpoints'] = {
                'auth': '/api/auth/*',
                'business': '/api/business/*',
                'test': '/api/test/*',
                'user': '/api/user/*',
                'monitoring': '/api/monitoring/*',
                'health': '/health/summary'
            }
            payload['frontend'] = 'https://fikirisolutions.com'
        return jsonify(payload)

    @app.route('/api/health/live')
    def api_health_live():
        """
        Liveness probe only: no database or Redis.
        Point Render healthCheckPath here — Render times out after 5s; /api/health can exceed
        that when SQLite is locked or Redis is slow to connect.
        """
        return jsonify({
            'status': 'ok',
            'service': 'fikiri-backend',
            'timestamp': datetime.now().isoformat(),
        }), 200

    @app.route('/api/health/ready')
    def api_health_ready():
        """Readiness with startup state visibility."""
        services_ready = _startup_state.get("services_ready", False)
        status = "ready" if services_ready else "starting"
        if _startup_state.get("services_error"):
            status = "degraded"
        return jsonify({
            "status": status,
            "services_ready": services_ready,
            "services_error": _startup_state.get("services_error"),
            "startup": {
                "started_at": _startup_state.get("services_started_at"),
                "finished_at": _startup_state.get("services_finished_at"),
            },
            "timestamp": datetime.now().isoformat(),
        }), 200 if status in ("ready", "starting") else 503

    @app.route('/api/health')
    def api_health_check():
        """
        Full readiness when called by browsers/monitors; fast liveness when probed by Render.
        Render often keeps Health Check Path on /api/health — UA is Render/1.0 (no DB/Redis).
        """
        ua = request.headers.get('User-Agent') or ''
        if 'Render/' in ua:
            return api_health_live()
        db_status = 'unknown'
        redis_status = 'unknown'
        try:
            from core.database_optimization import db_optimizer
            db_optimizer.probe_database_for_health()
            db_status = 'connected'
        except Exception:
            db_status = 'disconnected'
        try:
            from core.redis_connection_helper import get_redis_client
            client = get_redis_client(decode_responses=True, db=0)
            if client and client.ping():
                redis_status = 'connected'
            else:
                redis_status = 'disconnected'
        except Exception:
            redis_status = 'disconnected'
        # Public contract: healthy | degraded | unhealthy (uptime monitors expect these)
        if db_status != 'connected':
            overall = 'unhealthy'
        elif redis_status != 'connected':
            overall = 'degraded'
        else:
            overall = 'healthy'
        return jsonify({
            'status': overall,
            'database': db_status,
            'redis': redis_status,
            'timestamp': datetime.now().isoformat(),
            'version': '1.0.0',
            'message': 'Fikiri Solutions API is running',
            'service': 'fikiri-backend',
            'environment': os.getenv('FLASK_ENV', 'production')
        })

    @app.route('/api/errors', methods=['POST'])
    def ingest_client_error():
        """
        React ErrorBoundary client error reports (JSON). No auth; bounded payload; logs only.
        """
        max_bytes = 64 * 1024
        cl = request.content_length
        if cl is not None and cl > max_bytes:
            return jsonify({'ok': True}), 202
        raw = request.get_data(cache=True, as_text=True) or ''
        if len(raw.encode('utf-8', errors='replace')) > max_bytes:
            return jsonify({'ok': True}), 202
        try:
            payload = json.loads(raw) if raw.strip() else {}
        except (json.JSONDecodeError, TypeError):
            return jsonify({'ok': True}), 202
        if not isinstance(payload, dict):
            return jsonify({'ok': True}), 202

        msg = str(payload.get('message') or '')[:500]
        url = str(payload.get('url') or '')[:500]
        ts = str(payload.get('timestamp') or '')[:80]
        uid = str(payload.get('userId') or '')[:64]
        stack = str(payload.get('stack') or '')[:4000]
        comp = str(payload.get('componentStack') or '')[:4000]
        ua = str(payload.get('userAgent') or '')[:300]

        logger.warning(
            "frontend_client_error | ts=%s url=%s user_ref=%s msg=%s",
            ts,
            url,
            uid,
            msg,
        )
        if stack or comp:
            logger.debug(
                "frontend_client_error stacks | stack=%s | componentStack=%s | ua=%s",
                stack[:2000],
                comp[:2000],
                ua,
            )
        return jsonify({'ok': True}), 200
    
    # Single limiter attached to app so exemptions apply
    if LIMITER_AVAILABLE and _app_limiter is not None:
        try:
            _app_limiter.init_app(app)
            _app_limiter.exempt(health_summary)
            _app_limiter.exempt(api_health_live)
            _app_limiter.exempt(api_health_check)
            _app_limiter.exempt(ingest_client_error)
            # Read-only industry UI payloads (hot in k6 + dashboards); default hourly cap starved single workers.
            _app_limiter.exempt(get_industry_prompts)
            _app_limiter.exempt(get_industry_pricing)
            _app_limiter.exempt(get_industry_usage)
        except Exception as e:
            logger.warning(f"⚠️ Failed to exempt health check routes from rate limiting: {e}")

    @app.route('/api/ai-response', methods=['POST'])
    def ai_response_direct():
        """Direct AI response endpoint for frontend (requires auth and respects AI budget)."""
        try:
            from core.secure_sessions import get_current_user_id
            from core.ai_budget_guardrails import ai_budget_guardrails
            data = request.get_json()
            if not data:
                return jsonify({'success': False, 'error': 'Request body cannot be empty'}), 400
            message = data.get('message', '')
            if not message:
                return jsonify({'success': False, 'error': 'Message is required'}), 400
            user_id = get_current_user_id()
            if not user_id:
                return jsonify({'success': False, 'error': 'Authentication required'}), 401
            from core.tier_usage_caps import check_tier_usage_cap

            tier_ok, tier_msg, tier_code = check_tier_usage_cap(
                user_id, "ai_responses", projected_increment=1
            )
            if not tier_ok:
                return jsonify(
                    {
                        "success": False,
                        "error": tier_msg,
                        "error_code": tier_code or "PLAN_LIMIT_EXCEEDED",
                    }
                ), 402

            budget_decision = ai_budget_guardrails.evaluate(user_id, projected_increment=1)
            if not budget_decision.allowed:
                msg = ("AI monthly budget cap reached. Upgrade or wait until next billing period."
                       if budget_decision.reason == "monthly_budget_cap_reached"
                       else "AI monthly budget approval required.")
                return jsonify({'success': False, 'error': msg, 'error_code': 'AI_BUDGET_SOFT_STOP'}), 402

            def _demo_fallback_payload(fallback_reason: str, user_message: str):
                """Placeholder when LLM is off or failed — must not mimic a real model success."""
                reasons = {
                    "LLM_DISABLED": (
                        "The AI model is not enabled or configured; returning a local placeholder response."
                    ),
                    "LLM_ERROR": (
                        "The AI call failed; returning a local placeholder response."
                    ),
                    "LLM_UNSUCCESSFUL": (
                        "The AI did not return a usable response; returning a local placeholder response."
                    ),
                }
                return {
                    "success": True,
                    "llm_used": False,
                    "fallback_reason": fallback_reason,
                    "data": {
                        "response_source": "demo_fallback",
                        "response": (
                            f"I understand you said: '{user_message}'. "
                            "This is a local placeholder from the Fikiri assistant while the "
                            "configured AI model is unavailable."
                        ),
                        "confidence": 0.35,
                        "intent": "general_inquiry",
                        "suggested_actions": [
                            "Connect your Gmail account",
                            "Set up email automation rules",
                            "View your dashboard analytics",
                        ],
                    },
                    "message": reasons.get(
                        fallback_reason,
                        "Returning a local placeholder response.",
                    ),
                }

            try:
                from core.ai.llm_router import LLMRouter
                router = LLMRouter()
                if not (router and router.client and router.client.is_enabled()):
                    return jsonify(_demo_fallback_payload("LLM_DISABLED", message))
                hdr_cid = request.headers.get("X-Correlation-ID")
                correlation_id = (
                    str(hdr_cid).strip() if hdr_cid and str(hdr_cid).strip() else str(uuid.uuid4())
                )
                llm_result = router.process(
                    input_data=message,
                    intent='general',
                    context={
                        'channel': 'ai_response_direct',
                        'source': 'ai_response_direct',
                        'user_id': user_id,
                        'correlation_id': correlation_id,
                    },
                )
                if llm_result.get("success") and llm_result.get("validated", True):
                    ai_budget_guardrails.record_ai_usage(user_id, 1)
                    return jsonify({
                        'success': True,
                        'llm_used': True,
                        'fallback_reason': None,
                        'data': {
                            'response_source': 'llm',
                            'response': llm_result.get('content', ''),
                            'confidence': 0.75,
                            'intent': 'general_inquiry',
                            'suggested_actions': [],
                        },
                        'message': 'AI response generated successfully',
                    })
            except Exception as llm_error:
                logger.error("AI response direct LLM failed: %s", llm_error)
                return jsonify(_demo_fallback_payload("LLM_ERROR", message))
            return jsonify(_demo_fallback_payload("LLM_UNSUCCESSFUL", message))
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    # Main endpoint
    @app.route('/')
    def home():
        """API information endpoint"""
        return jsonify({
            'message': 'Fikiri Solutions API',
            'status': 'running',
            'version': '1.0.0',
            'timestamp': datetime.now().isoformat(),
            'frontend': 'https://fikirisolutions.com'
        })

    @app.route('/supabase-todos')
    def supabase_todos():
        """Simple Supabase sample route to fetch todos."""
        if not supabase_client:
            return jsonify({
                'success': False,
                'error': 'Supabase client not configured'
            }), 503

        try:
            response = supabase_client.table('todos').select("*").execute()
            todos = response.data or []
            html = '<h1>Todos</h1><ul>'
            for todo in todos:
                html += f'<li>{todo.get("name", "Unnamed todo")}</li>'
            html += '</ul>'
            return html
        except Exception as exc:
            logger.error("Supabase todos query failed: %s", exc)
            return jsonify({
                'success': False,
                'error': 'Failed to fetch todos from Supabase'
            }), 500

    @app.route('/integrations/universal/fikiri-sdk.js')
    def serve_fikiri_universal_sdk():
        """Embed SDK for PublicChatbotWidget and external installs (same-origin or proxied)."""
        universal_dir = os.path.join(app.root_path, 'integrations', 'universal')
        return send_from_directory(
            universal_dir,
            'fikiri-sdk.js',
            mimetype='application/javascript',
            max_age=3600,
        )

    # Frontend routes
    @app.route('/dashboard')
    def dashboard():
        """Serve dashboard page"""
        return render_template('dashboard.html')
    
    # Demo routes
    @app.route('/demo/chatbot')
    def chatbot_demo():
        """Serve chatbot demo page"""
        if os.getenv('FLASK_ENV') != 'development':
            return jsonify({'success': False, 'error': 'Not found'}), 404
        try:
            demo_path = os.path.join(os.path.dirname(__file__), 'examples', 'chatbot', 'chatbot-demo.html')
            if os.path.exists(demo_path):
                with open(demo_path, 'r', encoding='utf-8') as f:
                    return f.read()
            return jsonify({'error': 'Demo file not found'}), 404
        except Exception as e:
            logger.error(f"Error serving demo: {e}")
            return jsonify({'error': str(e)}), 500
    
    @app.route('/demo/simple')
    def simple_chatbot_demo():
        """Serve simple chatbot demo page"""
        if os.getenv('FLASK_ENV') != 'development':
            return jsonify({'success': False, 'error': 'Not found'}), 404
        try:
            demo_path = os.path.join(os.path.dirname(__file__), 'examples', 'chatbot', 'simple-chatbot.html')
            if os.path.exists(demo_path):
                with open(demo_path, 'r', encoding='utf-8') as f:
                    return f.read()
            return jsonify({'error': 'Demo file not found'}), 404
        except Exception as e:
            logger.error(f"Error serving demo: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route('/demo/widget')
    def chatbot_widget_demo():
        """Serve chatbot widget demo (floating button + popup)"""
        if os.getenv('FLASK_ENV') != 'development':
            return jsonify({'success': False, 'error': 'Not found'}), 404
        try:
            demo_path = os.path.join(os.path.dirname(__file__), 'examples', 'chatbot', 'chatbot-widget.html')
            if os.path.exists(demo_path):
                with open(demo_path, 'r', encoding='utf-8') as f:
                    return f.read()
            return jsonify({'error': 'Demo file not found'}), 404
        except Exception as e:
            logger.error(f"Error serving demo: {e}")
            return jsonify({'error': str(e)}), 500

# Register blueprints
def register_blueprints(app):
    """Register all application blueprints with safe error handling"""
    
    # Core feature blueprints
    blueprints = [
        (appointments_bp, 'appointments'),
        (create_business_blueprint(), 'business'),
        (onboarding_bp, 'onboarding'),
        (billing_bp, 'billing'),
        (webhook_bp, 'webhook'),
        (crm_bp, 'crm'),
        (docs_forms_bp, 'docs_forms'),
        (migration_bp, 'migration'),
        (chatbot_bp, 'chatbot'),
        (public_chatbot_bp, 'public_chatbot'),
        (ai_analysis_bp, 'ai_analysis'),
        (workflow_templates_bp, 'workflow_templates'),
        (contact_bp, 'contact'),
        (monitoring_dashboard_bp, 'monitoring_dashboard'),
        (ai_bp, 'ai'),
        (dashboard_bp, 'dashboard'),
        (service_usage_bp, 'service_usage'),
        (auth_bp, 'auth'),
        (sso_bp, 'auth_sso'),
        (ai_assistant_demo_bp, 'ai_assistant_demo'),
        (business_bp, 'routes_business'),
        (jobs_bp, 'routes_jobs'),
        (user_bp, 'routes_user'),
        (monitoring_bp, 'routes_monitoring'),
        (expert_bp, 'routes_expert'),
        (kpi_bp, 'routes_kpi'),
        (integrations_bp, 'integrations'),
        (email_triage_bp, 'email_triage'),
        (site_chatbot_bp, 'site_chatbot'),
        (admin_site_chat_bp, 'admin_site_chat'),
        (admin_platform_bp, 'admin_platform'),
        (internal_automation_bp, 'internal_automation'),
        (product_analytics_bp, 'product_analytics'),
        (site_marketing_events_bp, 'site_marketing_events'),
    ]

    if os.getenv("GOOGLE_RISC_ENABLED", "").strip().lower() in ("1", "true", "yes"):
        blueprints.append((google_risc_bp, "google_risc"))
    
    # Add dev test blueprint in development
    if os.getenv('FLASK_ENV') == 'development':
        blueprints.append((dev_tests_bp, 'dev_tests'))
        blueprints.append((test_bp, 'routes_test'))
    
    # Register blueprints with error handling
    for bp, name in blueprints:
        try:
            app.register_blueprint(bp)
            logger.info(f"✅ Registered blueprint: {name}")
        except Exception as e:
            logger.error(f"❌ Failed to register blueprint {name}: {e}")
    
    # OAuth blueprint (conditional)
    if oauth:
        try:
            app.register_blueprint(oauth)
            logger.info("✅ OAuth blueprint registered")
        except Exception as e:
            logger.error(f"❌ OAuth blueprint failed: {e}")

# Create Flask app instance
app = create_app()

# Flask application object imported by wsgi.py after gevent monkey-patching.
# Flask-SocketIO 5.x: the SocketIO instance is NOT WSGI-callable (callable(socketio) is False).
# Gunicorn/Render must use wsgi:wsgi_app so patch_all() runs before app imports HTTPS clients.
wsgi_app = app

# Dev-only routes (bypass auth/plan gating; not registered in production/staging)
if os.getenv('FLASK_ENV') == 'development':
    @app.route('/api/dashboard/test-direct', methods=['GET'])
    def test_dashboard_direct():
        """Direct test endpoint for dashboard"""
        return jsonify({'success': True, 'message': 'Direct dashboard route is working'})

    @app.route('/api/dashboard/metrics-direct', methods=['GET'])
    def dashboard_metrics_direct():
        """Direct dashboard metrics endpoint"""
        try:
            metrics_data = {
                'success': True,
                'data': {
                    'user': {
                        'id': 1,
                        'name': 'Demo User',
                        'email': 'demo@example.com',
                        'onboarding_completed': True,
                        'onboarding_step': -1
                    },
                    'leads': {
                        'total': 45,
                        'new_today': 5,
                        'converted': 12,
                        'pending': 28
                    },
                    'emails': {
                        'processed_today': 125,
                        'replied': 89,
                        'pending': 36
                    },
                    'automation': {
                        'active_rules': 8,
                        'emails_sent': 234,
                        'success_rate': 94.5
                    }
                },
                'message': 'Dashboard metrics retrieved successfully'
            }
            return jsonify(metrics_data)
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500

    @app.route('/api/test-simple', methods=['GET'])
    def test_simple():
        """Simple test endpoint"""
        return jsonify({'success': True, 'message': 'Simple test endpoint working'})

    @app.route('/api/repair-database', methods=['POST'])
    def repair_database():
        """Force database repair endpoint"""
        try:
            from core.database_optimization import db_optimizer
            logger.info("🔧 Forcing database repair...")
            db_optimizer._repair_database()
            return jsonify({
                'success': True,
                'message': 'Database repair completed successfully'
            })
        except Exception as e:
            logger.error(f"❌ Database repair failed: {e}")
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500

if __name__ == '__main__':
    # Use app already created at module level (create_app() above) — avoid duplicate init
    port = int(os.getenv('PORT') or os.getenv('FLASK_RUN_PORT', 8081))
    debug = os.getenv('FLASK_ENV') == 'development'
    # Default to loopback; set FIKIRI_BIND_LAN=1 (or FLASK_BIND_HOST=0.0.0.0) for LAN access.
    if (os.getenv('FIKIRI_BIND_LAN') or '').strip().lower() in ('1', 'true', 'yes', 'on'):
        host = '0.0.0.0'
    else:
        host = (os.getenv('FLASK_BIND_HOST') or '127.0.0.1').strip() or '127.0.0.1'

    if app.socketio:
        logger.info(f"🚀 Starting Flask server with SocketIO on {host}:{port}")
        # Flask-SocketIO 5.6+ refuses to run Werkzeug in non-TTY environments unless
        # we explicitly allow it. Safe to allow only in development.
        app.socketio.run(
            app,
            host=host,
            port=port,
            debug=debug,
            use_reloader=False,
            allow_unsafe_werkzeug=debug,
        )
    else:
        logger.info(f"🚀 Starting Flask server on {host}:{port}")
        app.run(host=host, port=port, debug=debug, threaded=True, use_reloader=False)
