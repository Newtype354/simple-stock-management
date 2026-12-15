# Simpler Stock Management

> **Authors:** newtype354, daniel3200u, Heeeevi  
> *Forked and improved from the original project by **danbright**.*

Simpler Stock Management (SSM) is a Django web application for tracking inventory at a central warehouse and its shop branches. Shop users request stock transfers; warehouse managers review and dispatch them. The application also supports spreadsheet-based stock synchronization, role-based access, and optional email notifications.

This report combines the project documentation with the architecture and CI/CD overview in [Simpler Stock Management.pdf](Simpler%20Stock%20Management.pdf). The PDF also describes low-stock alerts and urgent transfer prioritization as a proposed feature; those features are not present in the current application code.

## Key improvements in this fork

- **Automatic group setup:** Running migrations automatically creates the three required groups (`managers`, `shop_users`, and `receive_mail`) along with the default application configuration. Users no longer need to access the Django/SSM admin backend (`/admin/`) or Django shell to create these groups manually.
- **Automatic superuser role assignment:** Every superuser account is automatically added to the `managers` group upon creation, giving immediate access to the main manager/admin dashboard without extra setup steps.
- **Shop user creation directly from the Admin Dashboard:** Administrators no longer need to go through the Django/SSM admin panel (`/admin/`) to create user accounts. Every shop user can now be created directly from the main **Admin / Warehouse Manager Dashboard** (and is automatically assigned to `shop_users`), so admins only need to open their dashboard and keep going.

## Application at a glance

- **Warehouse managers** maintain inventory, process pending branch requests, dispatch or cancel transfers, and configure application options.
- **Shop users** view their branch stock and request items from the warehouse.
- **Inventory data** uses SKU as the item identifier. Spreadsheet upload can add or update items and, when enabled, delete database records absent from the uploaded source-of-truth spreadsheet.
- **Transfers** remain pending until a manager dispatches or cancels them. Stock counts change on dispatch.
- **Optional email notifications** notify users in the configured recipient group when a transfer request is submitted.
- **Search, sorting, and pagination** help users work with inventory lists. Stock can be exported to Excel.

## Screenshots

### Warehouse manager

![Warehouse manager dashboard](report/docs/warehouse-dashboard.png)

#### Updated warehouse manager interface

The refreshed warehouse interface organizes stock management into clear cards for warehouse inventory, adding items, pending transfers, spreadsheet data management, and shop user accounts. Search fields and pagination make the inventory and transfer lists easier to navigate, while the responsive layout keeps common manager actions together on one screen.

![Updated warehouse manager interface](report/docs/image.png)

### Shop user

![Shop user dashboard](report/docs/shop-dashboard.png)

## Architecture and technology

The application follows the version 5 rewrite described in the PDF: the user interface is served by Django templates and uses jQuery for browser interactions, rather than running as a separate React application.

| Layer | Technology | Role |
| --- | --- | --- |
| Backend | Python, Django | Web application, authentication, ORM, admin, and business logic |
| API | Django REST Framework | Authenticated item, shop stock, and transfer endpoints |
| Frontend | Django templates, HTML5, CSS, jQuery | Server-rendered screens and interactive stock workflows |
| UI library | Bootstrap 5.3.8 | Responsive layout and form components, loaded from jsDelivr |
| Database | SQLite by default; PostgreSQL supported | Persistent stock, users, and transfer records |
| Spreadsheet handling | pandas, openpyxl, natsort | Excel import/export and natural SKU ordering |
| Web serving | Gunicorn and gevent | Production WSGI application serving |
| Security and mail | django-axes, django-anymail | Login throttling and optional email integration |
| CI/CD | GitHub Actions, Azure App Service (workflow configured) | Automated checks and branch-based staging/production deployment |

The repository workflow is [.github/workflows/ci-cd.yaml](.github/workflows/ci-cd.yaml). It defines quality checks and automated tests, then deploys pushes to `development` to staging and pushes to `main` to production, using repository secrets for Azure and database credentials. The workflow file is existing project configuration and is not changed by this report.

## Project plan

The schedule below summarizes the team plan in the [project planning spreadsheet](https://docs.google.com/spreadsheets/d/12hZyeHdzxBY5cWkwJY7tsdQRc0wZ48prou8kec2k-Es/edit?gid=0#gid=0). Names, dates, and statuses follow the sheet; “In progress” is retained as recorded there.

| Week | Planned work | Owner(s) | Status in sheet |
| --- | --- | --- | --- |
| 1 (18–19 Nov 2026) | Select the project; document the technology stack and dependency management; draft the initial pipeline plan | All members; Bagus Subekti; Daniel Sandi; Hafiyuddin | Completed |
| 2 (23–24 Nov 2026) | Review progress and discuss the stack/pipeline; start deployment-dependency and code-testing pipelines; try deploying to Azure | All members; Bagus Subekti; Daniel Sandi; Hafiyuddin | Completed |
| 3 (30 Nov–10 Dec 2026) | Review and refine the pipeline; prepare project-management documentation; continue CI testing and Azure deployment; improve the main UI and login; automate group setup, database migrations, and static-file collection; add end-to-end and SQL-injection testing | Bagus Subekti; Daniel Sandi; Hafiyuddin | Completed, with CI code testing and Azure deployment evaluation listed as in progress |

The spreadsheet lists end-to-end testing twice as separate tasks (task numbers 15 and 17). This summary groups them under the same work item while retaining the sheet’s overall status.

## Main workflows

### Stock administration

Managers can add and edit warehouse stock, including SKU, description, retail price, and quantity. The app supports spreadsheet import/export, configurable upload and deletion behavior, configurable page size, and warehouse maintenance mode.

### Branch requests and dispatch

Shop users enter requested quantities and submit a transfer request. Managers can update, dispatch, or cancel pending requests. Dispatch is the point at which warehouse stock decreases and branch stock increases. Email notifications can be enabled for the configured manager group.

### Authentication and access

Django authentication and groups distinguish managers from shop users. With our improvements, the `managers`, `shop_users`, and `receive_mail` groups are provisioned automatically, superusers are automatically grouped into `managers`, and shop user accounts can be created directly from the main Admin / Warehouse Manager Dashboard—eliminating the need to visit the separate Django/SSM admin backend (`/admin/`) for user or group setup. (The `/admin/` panel remains available for optional advanced configuration.) Login attempts are protected by django-axes. API endpoints require authentication by default and use session authentication, throttling, and custom pagination.

## Run locally

The checked-in `requirements.txt` is the runtime dependency list. Use Python 3.12 or newer (the repository Pipfile specifies Python 3.13; CI uses Python 3.12). Commands below are run from the repository root.

1. Create and activate a virtual environment, then install dependencies:

   ```bash
   python -m venv .venv
   # Windows PowerShell
   .\.venv\Scripts\Activate.ps1
   # macOS/Linux: source .venv/bin/activate
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   ```

2. Create a local environment file from the template:

   ```bash
   # Windows PowerShell
   Copy-Item .env_default .env
   # macOS/Linux: cp .env_default .env
   ```

   For local development, set `DJANGO_DEBUG=True`, `DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost`, and replace `DJANGO_SECRET_KEY` with a generated secret. Set `LOG_FILE` to a writable file path; create its parent directory first. The supplied `.env_default` is configured for a non-debug deployment, so adjust these values before local HTTP use. Keep `.env` private.

3. Prepare the database and start the development server:

   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   python manage.py runserver
   ```

4. Open <http://127.0.0.1:8000/> and sign in with your superuser account to access the **Admin / Warehouse Manager Dashboard** right away:
   - You **do not** need to access the Django/SSM admin panel (`/admin/`) to create the `managers`, `shop_users`, or `receive_mail` groups—they are created automatically during `migrate`, and your superuser is automatically placed in the `managers` group.
   - You **no longer** need to create users from the `/admin/` backend—every `shop_users` account can be created directly from the main Admin / Warehouse Manager Dashboard, so the admin only needs to open their dashboard and keep going.
   - *(Optional)* If you want to adjust advanced SSM App Configuration settings (such as spreadsheet upload deletions, email notifications, or rows per page), `/admin/` remains available at <http://127.0.0.1:8000/admin/>.

The app uses SQLite by default and creates `db.sqlite3` in the repository root. To use PostgreSQL, configure `DB_ENGINE=django.db.backends.postgresql` and the `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT` environment variables. Keep production credentials and secrets out of source control.

## Production deployment

The repository’s GitHub Actions workflow deploys to Azure App Service and migrates its PostgreSQL staging or production database on the corresponding branch push. Configure the workflow’s Azure and database GitHub secrets and the App Service environment variables before using those jobs. For another Linux host, run Gunicorn behind a TLS-terminating reverse proxy and configure the forwarded HTTPS header; with `DJANGO_DEBUG=False`, the application enables HTTPS redirects, secure cookies, and HSTS. Create the configured log file with write access for the application user and run migrations before serving traffic.

The original example service image is kept with the other README imagery:

![Example Gunicorn systemd service configuration](report/docs/gunicorn-systemd-example.png)

## Testing

Install development tools and Chromium for the browser tests:

```bash
python -m pip install pytest pytest-django pytest-playwright
python -m playwright install chromium
```

Run the test suite from the repository root:

```bash
python -m pytest                  # full suite, including browser end-to-end tests
python -m pytest -m "not e2e"     # backend tests only
python -m pytest tests/test_security.py
```

The test configuration uses a dedicated settings module and an isolated test database.

## Security and deployment notes

The project includes security controls such as CSRF protection, a Content Security Policy, secure production cookie settings, login throttling, and authorization checks. The release notes describe a focused AI security review and fixes for identified issues; this is not a professional third-party audit. Deploy conservatively, keep dependencies updated, and maintain remote backups of production data.

## Authors and acknowledgments

- **Authors:** newtype354, daniel3200u, Heeeevi
- **Upstream credit:** This project was forked and improved from **danbright**.

## Project documentation

- [Architecture and technology stack report (PDF)](Simpler%20Stock%20Management.pdf)
- [Release notes](RELEASE_NOTES.md)
- [License](LICENSE) — GPL-3.0

Current application version: **v5.3.0-beta**.
