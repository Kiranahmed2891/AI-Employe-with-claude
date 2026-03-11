================================================================================
 ODOO 17 COMMUNITY — SETUP GUIDE FOR WINDOWS
 Docker Compose — AI Employee Vault
================================================================================

OVERVIEW
--------
Odoo 17 Community Edition running via Docker Compose.
  - Odoo 17.0    → http://localhost:8069
  - PostgreSQL 15 → localhost:5432
  - All data persisted in named Docker volumes (survives container restarts)

PREREQUISITES
-------------
Docker Desktop for Windows must be installed and running.
Download: https://www.docker.com/products/docker-desktop/

Verify Docker is working:
   docker --version
   docker-compose --version

================================================================================
STARTING ODOO
================================================================================

Double-click:   odoo_setup.bat
Or run manually:
   cd D:\Digital_FTE_FINALE\odoo
   docker-compose up -d

The first run downloads images (~1.5 GB). Subsequent starts are instant.
Wait ~30 seconds after starting before opening the browser.

================================================================================
STOPPING ODOO
================================================================================

Double-click:   odoo_stop.bat
Or run manually:
   cd D:\Digital_FTE_FINALE\odoo
   docker-compose stop

Your data is ALWAYS preserved in Docker volumes when you stop containers.
To also remove containers (data kept):
   docker-compose down

To remove containers AND all data (DESTRUCTIVE — cannot be undone):
   docker-compose down -v

================================================================================
FIRST TIME SETUP — CREATE YOUR DATABASE
================================================================================

1. Start Odoo:   odoo_setup.bat

2. Open database manager:
   http://localhost:8069/web/database/manager

3. Click "Create Database"

4. Fill in:
   Master Password : admin123
   Database Name   : odoo  (or any name you like)
   Email           : your email address
   Password        : your admin user password
   Language        : English (or your preference)
   Country         : Your country
   Demo Data       : check this if you want sample records to explore

5. Click "Create Database" — wait 1-2 minutes for initialisation.

6. You will be automatically logged in as the administrator.

================================================================================
ACCESSING ODOO AFTER SETUP
================================================================================

Main URL:      http://localhost:8069
Login page:    http://localhost:8069/web/login
Admin panel:   http://localhost:8069/odoo/settings  (Settings → Technical)

Log in with the email and password you set during database creation.

================================================================================
MASTER PASSWORD (Admin Panel)
================================================================================

The master password controls access to the database manager.
It is set in:   D:\Digital_FTE_FINALE\odoo\config\odoo.conf

   admin_passwd = admin123

Change it by editing odoo.conf and restarting Odoo:
   docker-compose restart odoo

================================================================================
MANAGING CONTAINERS
================================================================================

View running containers:
   docker ps

View Odoo logs (live):
   docker logs -f odoo_app

View PostgreSQL logs:
   docker logs -f odoo_db

Restart only Odoo (after config change):
   docker-compose restart odoo

Restart both services:
   docker-compose restart

================================================================================
ADDING CUSTOM MODULES
================================================================================

Place your custom .py modules in:
   D:\Digital_FTE_FINALE\odoo\addons\

Then restart Odoo and activate developer mode:
   Settings → General Settings → Developer Tools → Activate developer mode

Then update the apps list:
   Apps → Update Apps List

================================================================================
FILE REFERENCE
================================================================================

   odoo\docker-compose.yml     — Docker service definitions
   odoo\config\odoo.conf       — Odoo configuration (admin password, DB settings)
   odoo\addons\                — Custom modules folder (mount: /mnt/extra-addons)
   odoo_setup.bat              — Start Odoo + open browser
   odoo_stop.bat               — Stop Odoo containers

Docker volumes (managed by Docker, not in vault folder):
   odoo_data                   — Odoo filestore, sessions, attachments
   postgres_data               — PostgreSQL database files

================================================================================
TROUBLESHOOTING
================================================================================

"Docker is not running"
   → Start Docker Desktop from the Start menu
   → Wait for the whale icon in the system tray to stop animating

"Port 8069 already in use"
   → Another app is using port 8069
   → Change the port in docker-compose.yml:  "8080:8069"  (host:container)
   → Access Odoo at http://localhost:8080

"Database connection error on first load"
   → PostgreSQL is still starting up — wait 30 seconds and refresh
   → Check DB logs: docker logs odoo_db

"Cannot connect to PostgreSQL on port 5432"
   → Another PostgreSQL instance may be running
   → Change the port in docker-compose.yml under db: ports: "5433:5432"

Forgot admin user password
   → Go to: http://localhost:8069/web/reset_password
   → Or reset via: docker exec -it odoo_app odoo --config /etc/odoo/odoo.conf shell
      (then use Python to reset the password)

Odoo container keeps restarting
   → Check logs: docker logs odoo_app
   → Most common cause: odoo.conf misconfiguration or DB not ready

================================================================================
BACKUP
================================================================================

Backup via Odoo web interface (recommended):
   http://localhost:8069/web/database/manager
   → Backup → Download

Or dump PostgreSQL directly:
   docker exec odoo_db pg_dump -U odoo odoo > backup_odoo_%date%.sql

================================================================================
