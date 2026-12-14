"""``butler`` subcommands provided by obs_vista.

They are found through ``DAF_BUTLER_PLUGINS``, which ``ups/obs_vista.table``
points at ``resources.yaml`` in this directory.
"""

__all__ = ("ingest_confidence",)

import click

from .. import confidence

TRANSFER_MODES = ["auto", "link", "symlink", "hardlink", "copy", "move", "relsymlink", "direct"]


@click.command(short_help="Ingest CASU confidence maps for ingested VIRCAM raws.")
@click.argument("repo")
@click.argument("locations", nargs=-1, required=True)
@click.option("--output-run", default="VIRCAM/confidence", show_default=True,
              help="RUN collection to ingest into.")
@click.option("-t", "--transfer", type=click.Choice(TRANSFER_MODES), default="auto", show_default=True,
              help="How to put the files in the repository.")
def ingest_confidence(repo, locations, output_run, transfer):
    """Ingest the CASU confidence maps (*_conf.fit) in LOCATIONS into REPO.

    LOCATIONS are files, directories (searched recursively) or glob
    patterns. Each detector becomes one ``confidence`` dataset, matched to its
    raw by the exposure number and detector in its header, so ingest the raws
    first.
    """
    refs = confidence.ingest_confidence(repo, locations, run=output_run, transfer=transfer)
    click.echo(f"Ingested {len(refs)} confidence maps into {output_run}")
