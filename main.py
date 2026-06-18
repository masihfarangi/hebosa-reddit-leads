"""
Hebosa Reddit Lead Discovery System — CLI Entry Point
"""
import click
import os
import sys
from dotenv import load_dotenv

load_dotenv()

from src.utils.logger import setup_logger
from src.utils.config import config

logger = setup_logger(config.log_level, config.log_file)


@click.group()
def cli():
    """Hebosa Reddit Lead Discovery System"""
    pass


@cli.command()
def run():
    """Run a single monitoring pass right now."""
    from src.monitoring_engine import MonitoringEngine
    click.echo("🚀 Starting monitoring run...")
    engine = MonitoringEngine()
    result = engine.run_once()
    click.echo(f"✅ Complete!")
    click.echo(f"   Posts fetched:   {result['posts_fetched']}")
    click.echo(f"   Posts analyzed:  {result['posts_analyzed']}")
    click.echo(f"   Leads found:     {result['leads_found']}")
    click.echo(f"   Total in DB:     {result['total_leads_in_db']}")


@cli.command()
def schedule():
    """Start the scheduler (runs every 48-72 hours automatically)."""
    from src.monitoring_engine import MonitoringEngine
    click.echo("⏰ Starting scheduler (runs every 48-72 hours)...")
    click.echo("   Press Ctrl+C to stop.")
    engine = MonitoringEngine()
    engine.run_scheduler()


@cli.command()
def init_db():
    """Initialize the database schema."""
    from src.database.models import init_db as _init_db
    _init_db()
    click.echo("✅ Database initialized successfully.")


@cli.command()
@click.option("--format", "fmt", type=click.Choice(["csv", "excel", "pdf", "all"]), default="csv")
@click.option("--min-score", default=60, help="Minimum lead score to export")
def export(fmt, min_score):
    """Export leads to file(s)."""
    from src.database.models import init_db as _init_db, get_session_factory
    from src.database.repository import LeadRepository
    from src.exporters import export_csv, export_excel, export_pdf

    engine = _init_db()
    session = get_session_factory(engine)()
    repo = LeadRepository(session)
    leads = repo.get_leads(min_score=min_score)
    session.close()

    if not leads:
        click.echo("No leads found with current filters.")
        return

    click.echo(f"Exporting {len(leads)} leads...")

    if fmt in ("csv", "all"):
        path = export_csv(leads)
        click.echo(f"✅ CSV: {path}")

    if fmt in ("excel", "all"):
        path = export_excel(leads)
        click.echo(f"✅ Excel: {path}")

    if fmt in ("pdf", "all"):
        path = export_pdf(leads)
        click.echo(f"✅ PDF: {path}")


@cli.command()
def dashboard():
    """Launch the Streamlit dashboard."""
    import subprocess
    dashboard_path = os.path.join(os.path.dirname(__file__), "dashboard", "app.py")
    port = os.getenv("DASHBOARD_PORT", "8501")
    click.echo(f"🌐 Launching dashboard at http://localhost:{port}")
    subprocess.run([
        sys.executable, "-m", "streamlit", "run", dashboard_path,
        "--server.port", port,
        "--server.address", "0.0.0.0",
    ])


@cli.command()
def status():
    """Show system status and database stats."""
    from src.database.models import init_db as _init_db, get_session_factory
    from src.database.repository import LeadRepository

    engine = _init_db()
    session = get_session_factory(engine)()
    repo = LeadRepository(session)

    total = repo.count_leads()
    avg = repo.average_score()
    last_run = repo.get_last_run()
    session.close()

    click.echo("─" * 40)
    click.echo("  Hebosa Lead Discovery — Status")
    click.echo("─" * 40)
    click.echo(f"  Total leads in DB:  {total}")
    click.echo(f"  Average score:      {avg}")
    if last_run:
        click.echo(f"  Last run:           {last_run.started_at.strftime('%Y-%m-%d %H:%M UTC') if last_run.started_at else 'N/A'}")
        click.echo(f"  Last run status:    {last_run.status}")
        click.echo(f"  Posts analyzed:     {last_run.posts_analyzed}")
        click.echo(f"  Leads found:        {last_run.leads_found}")
    else:
        click.echo("  Last run:           Never")
    click.echo("─" * 40)


if __name__ == "__main__":
    cli()
