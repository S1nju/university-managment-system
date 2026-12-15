# Technical Architecture & 10,000-User Scaling Guide

This document describes the production deployment architecture for **ENPO Oran University Management System (Odoo 18.0 + OpenEduCat)** designed to handle **10,000+ concurrent users** (students, faculty, tutors, partner companies, and administrators).

---

## High-Level System Architecture

```mermaid
flowchart TB
    Users["10,000+ Students, Faculty, Companies & Admins"] -->|"HTTPS / TLS 1.3 (HTTP/2)"| Nginx["Nginx Reverse Proxy\n(Static Cache, Gzip, Rate Limit, WS Upgrade)"]

    Nginx -->|"/web/static/* & /*/static/*"| StaticCache["Nginx Edge Static Cache"]
    Nginx -->|"/websocket"| OdooWS["Odoo Gevent / Evented\n(port 8072)"]
    Nginx -->|"HTTP Requests"| OdooApp["Odoo 18 App Cluster\n(Multi-Worker, port 8069)"]

    OdooApp --> Redis["Redis\n(Shared Sessions & Cache)"]
    OdooApp --> PgBouncer["PgBouncer\n(Transaction Pooling)"]
    OdooWS --> PgBouncer
    PgBouncer --> Postgres["PostgreSQL 14+\n(Primary + Read Replica)"]
    OdooApp --> Filestore["Shared Filestore / S3\n(Student CVs, Job Photos, Attachments)"]
```

---

## 1. Nginx Reverse Proxy Configuration

Nginx sits in front of the Odoo cluster to:
- Terminate **TLS 1.3 / HTTPS** and serve **HTTP/2**
- Offload all static assets (`/web/static/`, `/openeducat_student_jobs/static/`, etc.) with `expires 7d` and `gzip`/`brotli` compression
- Route `/websocket` traffic to Odoo's evented port (`8072`)
- Apply rate-limiting (`limit_req_zone`) on `/web/login` and `/campus/*` POST endpoints
- Maintain persistent `keepalive` upstream connections to Odoo workers

### Production `nginx.conf`

```nginx
upstream odoo_app {
    least_conn;
    server 127.0.0.1:8069 weight=1 max_fails=3 fail_timeout=30s;
    # Add additional horizontally scaled Odoo instances here:
    # server 10.0.1.11:8069 weight=1 max_fails=3 fail_timeout=30s;
    # server 10.0.1.12:8069 weight=1 max_fails=3 fail_timeout=30s;
    keepalive 64;
}

upstream odoo_ws {
    server 127.0.0.1:8072;
    keepalive 32;
}

limit_req_zone $binary_remote_addr zone=login_limit:10m rate=10r/m;
limit_req_zone $binary_remote_addr zone=campus_post:10m rate=30r/m;

map $http_upgrade $connection_upgrade {
    default upgrade;
    ''      close;
}

server {
    listen 80;
    server_name campus.enp-oran.dz;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name campus.enp-oran.dz;

    ssl_certificate     /etc/letsencrypt/live/campus.enp-oran.dz/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/campus.enp-oran.dz/privkey.pem;
    ssl_protocols       TLSv1.2 TLSv1.3;
    ssl_session_cache   shared:SSL:20m;
    ssl_session_timeout 1d;

    client_max_body_size 32m;
    proxy_read_timeout 300s;
    proxy_connect_timeout 60s;
    proxy_send_timeout 300s;

    # Compression
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_types text/plain text/css text/xml application/json application/javascript application/xml+rss image/svg+xml;

    # Security Headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;

    # Static Assets Caching
    location ~* ^/(web|openeducat_.*|theme_web_openeducat)/static/ {
        proxy_pass http://odoo_app;
        proxy_cache_valid 200 7d;
        expires 7d;
        add_header Cache-Control "public, immutable";
    }

    # WebSocket / Longpolling
    location /websocket {
        proxy_pass http://odoo_ws;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection $connection_upgrade;
        proxy_set_header X-Forwarded-Host $http_host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # Rate-limited Login
    location = /web/login {
        limit_req zone=login_limit burst=10 nodelay;
        proxy_pass http://odoo_app;
        proxy_set_header X-Forwarded-Host $http_host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Real-IP $remote_addr;
    }

    # Main Application
    location / {
        proxy_pass http://odoo_app;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_set_header X-Forwarded-Host $http_host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_redirect off;
    }
}
```

---

## 2. Odoo 18 Multi-Worker Tuning (`odoo.conf`)

For 10,000+ users, run Odoo in **multi-worker mode** behind Nginx with `proxy_mode = True`:

```ini
[options]
proxy_mode = True
workers = 17
max_cron_threads = 2
gevent_port = 8072
limit_memory_soft = 2147483648
limit_memory_hard = 2684354560
limit_time_cpu = 120
limit_time_real = 240
db_maxconn = 64
```

- **Worker Sizing Formula**: `workers = (2 * CPU_CORES) + 1` (e.g., 8 vCPUs → 17 workers). Each worker handles ~6–10 concurrent requests, and horizontal nodes behind `upstream odoo_app` scale linearly.
- **Database Pooling (PgBouncer)**: Place PgBouncer in `transaction` pool mode between Odoo and PostgreSQL (`max_client_conn = 2000`, `default_pool_size = 100`) so thousands of concurrent student requests reuse database connections cleanly.
- **Session & Filestore Sharing**: Mount `/var/lib/odoo/filestore` on shared NFS/EFS storage so uploaded student CVs (`op.student.cv_file`) and job photos (`op.student.job.image_1920`) are accessible from every app node.
