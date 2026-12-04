from core.stage import Context, Stage


class ScrapeStage(Stage):
    @property
    def name(self) -> str:
        return "scrape"

    def run(self, ctx: Context) -> None:
        from pipeline.scraper import SCRAPED_COMPANIES, run_all_scrapers
        run_all_scrapers()
        ctx.data["companies"] = list(SCRAPED_COMPANIES.values())


class EnrichStage(Stage):
    @property
    def name(self) -> str:
        return "enrich"

    def run(self, ctx: Context) -> None:
        companies = ctx.data.get("companies", [])
        from pipeline.ai_enricher import run_ai_enrichment
        enriched, gemini_cold_mail = run_ai_enrichment(companies)
        ctx.data["companies"] = enriched
        ctx.data["gemini_cold_mail"] = gemini_cold_mail
        from pipeline.nim_enricher import run_nim_enrichment
        enriched2, nim_cold_mail = run_nim_enrichment(ctx.data.get("companies", []))
        ctx.data["companies"] = enriched2
        ctx.data["nim_cold_mail"] = nim_cold_mail


class ExportStage(Stage):
    @property
    def name(self) -> str:
        return "export"

    def run(self, ctx: Context) -> None:
        from pipeline.excel_exporter import export_to_excel
        companies = ctx.data.get("companies", [])
        output_path = ctx.config.get("output", "data/samples/bangalore_ai_companies_enriched.xlsx")
        export_to_excel(
            companies, output_path,
            cold_mail_template=ctx.data.get("gemini_cold_mail", ""),
            nim_cold_mail_pack=ctx.data.get("nim_cold_mail", ""),
        )


class DevDiscoveryStage(Stage):
    @property
    def name(self) -> str:
        return "discover-dev"

    def run(self, ctx: Context) -> None:
        from dev_discovery.orchestrator import run
        limit = int(ctx.config.get("limit", 50))
        count = run(limit_per_source=limit, dry_run=ctx.config.get("dry_run", False))
        ctx.data["devs_discovered"] = count


class ScholarStage(Stage):
    @property
    def name(self) -> str:
        return "discover-scholar"

    def run(self, ctx: Context) -> None:
        from dev_discovery.sources.scholar import discover
        limit = int(ctx.config.get("limit", 50))
        devs = discover(limit=limit)
        ctx.data["scholar_devs"] = devs
        print(f"[scholar] Found {len(devs)} researchers")


class IncubatorStage(Stage):
    @property
    def name(self) -> str:
        return "discover-incubators"

    def run(self, ctx: Context) -> None:
        from incubator_discovery.sources import run as incubator_run
        incubator_run(dry_run=ctx.config.get("dry_run", False))


class ColdMailStage(Stage):
    @property
    def name(self) -> str:
        return "cold-mail"

    def run(self, ctx: Context) -> None:
        from pipeline.cold_mail_automation import run_cold_mail_pipeline
        limit = int(ctx.config.get("limit", 10))
        run_cold_mail_pipeline(limit=limit)


class HardwareResearchStage(Stage):
    @property
    def name(self) -> str:
        return "discover-hardware"

    def run(self, ctx: Context) -> None:
        from pipeline.research_hardware import run_hardware_research
        output = run_hardware_research()
        ctx.data["hardware_research_file"] = output
