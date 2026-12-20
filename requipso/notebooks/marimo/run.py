import marimo

__generated_with = "0.23.14"
app = marimo.App(width="medium")


@app.cell
def _():
    import json
    from importlib.metadata import version
    from pathlib import Path

    import marimo as mo
    from platformdirs import user_config_path

    # config_path = Path(__file__).parent / ".requipso_last.json"
    config_path_parent = user_config_path(appname="requipso")
    config_path_parent.mkdir(parents=True, exist_ok=True)
    config_path = config_path_parent / ".requipso_last.json"

    def load_config() -> dict:
        try:
            return json.loads(config_path.read_text())  # type: ignore
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def save_config(
        data_dir: str,
        sheet_name: str,
        storage: str,
        profile_name: str | None,
        region_name: str,
        endpoint_url: str,
    ) -> None:
        config_path.write_text(
            json.dumps(
                {
                    "data_dir": data_dir,
                    "sheet_name": sheet_name,
                    "storage": storage,
                    "profile_name": profile_name,
                    "region_name": region_name,
                    "endpoint_url": endpoint_url,
                }
            )
        )

    version = version("requipso")
    last_config = load_config()
    return Path, config_path, last_config, mo, save_config, version


@app.cell
def _(config_path, mo, version):
    mo.md(
        "# Requipso\n\n"
        + f"* Version installée: {version}\n"
        + "* [Documentation en ligne](https://ipsosante.github.io/requipso/)\n"
        + "* [Documentation de la base](https://dbdocs.io/redipsosantefr/red)\n"
        + f"* Fichier de configuration: {config_path}"
    )
    return


@app.cell
def _(mo):
    import graphviz as _graphviz

    try:
        _graphviz_version = _graphviz.version()
        _graphviz_status = mo.md("")
    except _graphviz.ExecutableNotFound:
        _graphviz_status = mo.vstack(
            [
                mo.md(
                    "⚠️ **Graphviz executable n'est pas installé ou n'est pas dans le PATH.**\n"
                    "Installez Graphviz via un terminal (voir plus bas), puis relancez requipso :"
                ),
                mo.ui.tabs(
                    {
                        "macOS": mo.md(
                            """
    ### Installer Graphviz sur macOS

    Avec Homebrew :

    ```bash
    brew install graphviz
    ```

    Vérifier l'installation :

    ```bash
    dot -V
    ```
    """
                        ),
                        "Linux / WSL": mo.md(
                            """
    ### Installer Graphviz sur Linux ou WSL

    Debian / Ubuntu / WSL Ubuntu :

    ```bash
    sudo apt update
    sudo apt install graphviz
    ```

    Fedora :

    ```bash
    sudo dnf install graphviz
    ```

    Vérifier l'installation :

    ```bash
    dot -V
    ```
    """
                        ),
                        "Windows": mo.md(
                            """
    ### Installer Graphviz sur Windows

    Avec winget :

    ```powershell
    winget install graphviz
    ```

    Ou avec Chocolatey :

    ```powershell
    choco install graphviz
    ```

    Après installation, ouvrez un nouveau terminal et vérifiez :

    ```powershell
    dot -V
    ```

    Si la commande n'est pas reconnue, ajoutez le dossier `bin` de Graphviz au `PATH` Windows, puis redémarrez le terminal.
    """
                        ),
                    }
                ),
            ]
        )

    _graphviz_status
    return


@app.cell
def _(last_config, mo):
    saved_storage = last_config.get("storage", "Local")
    storage = mo.ui.radio(
        options=["Local", "S3"],
        value=saved_storage if saved_storage in ("Local", "S3") else "Local",
        inline=True,
        label="source des données",
    )
    storage
    return (storage,)


@app.cell
def _(Path, last_config, mo):
    local_saved = last_config.get("data_dir", "")
    if local_saved.startswith("s3://") or not local_saved:
        local_initial = Path.home()
    else:
        local_initial = Path(local_saved).parent

    local_browser = mo.ui.file_browser(
        initial_path=local_initial,
        selection_mode="directory",
        multiple=False,
        label="choisir le dossier local contenant les données",
    )
    return (local_browser,)


@app.cell
def _(last_config, mo):
    import boto3

    profiles = boto3.Session().available_profiles
    saved_profile = last_config.get("profile_name")
    profile_dropdown = mo.ui.dropdown(
        options=profiles,
        value=saved_profile if saved_profile in profiles else None,
        searchable=True,
        label="profil AWS",
        full_width=True,
    )
    region_input = mo.ui.text(
        value=last_config.get("region_name") or "",
        placeholder="fr-par",
        label="région",
        full_width=True,
    )
    endpoint_input = mo.ui.text(
        value=last_config.get("endpoint_url") or "",
        placeholder="https://s3.fr-par.scw.cloud",
        label="endpoint",
        full_width=True,
    )
    return boto3, endpoint_input, profile_dropdown, region_input


@app.cell
def _(
    endpoint_input,
    local_browser,
    mo,
    profile_dropdown,
    region_input,
    storage,
):
    if storage.value == "S3":
        s3_form = [profile_dropdown, region_input, endpoint_input]
        if not (
            profile_dropdown.value
            and region_input.value.strip()
            and endpoint_input.value.strip()
        ):
            s3_form.append(
                mo.md(
                    "renseigner le profil, la région et l'endpoint pour afficher les dossiers S3"
                )
            )
        source_ui = mo.vstack(s3_form)
    else:
        source_ui = local_browser
    source_ui
    return


@app.cell
def _(
    boto3,
    endpoint_input,
    last_config,
    mo,
    profile_dropdown,
    region_input,
    storage,
):
    import os

    from cloudpathlib import S3Client, S3Path

    profile_name = profile_dropdown.value
    region_name = region_input.value.strip()
    endpoint_url = endpoint_input.value.strip()
    s3_browser = None
    if storage.value == "S3" and profile_name and region_name and endpoint_url:
        session = boto3.Session(profile_name=profile_name, region_name=region_name)
        credentials = session.get_credentials()
        if credentials is None:
            raise RuntimeError(f"Aucun identifiant pour le profil AWS {profile_name!r}")
        frozen = credentials.get_frozen_credentials()
        os.environ["AWS_ACCESS_KEY_ID"] = frozen.access_key
        os.environ["AWS_SECRET_ACCESS_KEY"] = frozen.secret_key
        os.environ["AWS_REGION"] = region_name
        os.environ["AWS_DEFAULT_REGION"] = region_name
        os.environ["AWS_ENDPOINT_URL"] = endpoint_url
        if frozen.token:
            os.environ["AWS_SESSION_TOKEN"] = frozen.token
        else:
            os.environ.pop("AWS_SESSION_TOKEN", None)

        client = S3Client(boto3_session=session, endpoint_url=endpoint_url)
        previous_s3 = last_config.get("data_dir", "")
        if previous_s3.startswith("s3://"):
            initial_s3 = S3Path(previous_s3, client=client).parent
            if not initial_s3.is_dir():
                initial_s3 = S3Path("s3://", client=client)
        else:
            initial_s3 = S3Path("s3://", client=client)
        s3_browser = mo.ui.file_browser(
            initial_path=initial_s3,
            selection_mode="directory",
            multiple=False,
            label="choisir le dossier S3 contenant les données",
        )
    s3_browser
    return (s3_browser,)


@app.cell
def _(local_browser, s3_browser, storage):
    file_browser = s3_browser if storage.value == "S3" else local_browser
    return (file_browser,)


@app.cell
def _():
    from requipso.google import GoogleConnector

    google_connector = GoogleConnector()
    return (google_connector,)


@app.cell
def _(google_connector, last_config, mo):
    _options = sorted(google_connector.sheets)
    _last_sheet = last_config.get("sheet_name")
    _initial_value = _last_sheet if _last_sheet in _options else None

    sheet_dropdown = mo.ui.dropdown(
        options=_options,
        value=_initial_value,
        label="choisir le Google Sheet",
    )
    sheet_dropdown
    return (sheet_dropdown,)


@app.cell
def _(mo):
    patient_fraction = mo.ui.slider(
        start=0,
        stop=1,
        step=0.01,
        value=1,
        debounce=True,
        show_value=True,
        full_width=True,
        label="fraction de patients",
    )
    return (patient_fraction,)


@app.cell
def _(file_browser, google_connector, mo, patient_fraction, sheet_dropdown):
    from requipso import Data

    has_directory = file_browser is not None and len(file_browser.value) > 0
    mo.stop(
        not (has_directory and sheet_dropdown.value),
        mo.md(
            "renseigner le dossier contenant les données et choisir le Google Sheet pour continuer"
        ),
    )

    data_dir = str(file_browser.path(0))
    sheet_name = sheet_dropdown.value
    sheet_id = google_connector.sheets[sheet_name]

    data = Data(data_dir, patient_ids=float(patient_fraction.value))

    run_button = mo.ui.run_button(
        label="(re)lancer la pipeline",
        kind="success",
        tooltip="cliquer pour lancer la pipeline",
    )

    mo.vstack(
        [
            mo.md(f"**Dossier:** `{data_dir}`"),
            mo.md(
                f"**Google Sheet:** [{sheet_name}](https://docs.google.com/spreadsheets/d/{sheet_id}/edit)"
            ),
            patient_fraction,
            run_button,
        ]
    )
    return data, data_dir, run_button, sheet_name


@app.cell
def _(mo):
    get_pipeline_hash, set_pipeline_hash = mo.state(0)
    get_flowchart_url, set_flowchart_url = mo.state("")
    return (
        get_flowchart_url,
        get_pipeline_hash,
        set_flowchart_url,
        set_pipeline_hash,
    )


@app.cell
def _(
    Path,
    data,
    data_dir,
    endpoint_input,
    get_pipeline_hash,
    google_connector,
    mo,
    patient_fraction,
    profile_dropdown,
    region_input,
    run_button,
    save_config,
    set_flowchart_url,
    set_pipeline_hash,
    sheet_name,
    storage,
):
    mo.stop(not run_button.value)

    get_success_pipeline, set_success_pipeline = mo.state(False)
    get_success_descriptive, set_success_descriptive = mo.state(False)

    import time

    from requipso.pipeline_loader import PipelineBuilder

    save_config(
        data_dir,
        sheet_name,
        storage.value or "Local",
        profile_dropdown.value,
        region_input.value.strip(),
        endpoint_input.value.strip(),
    )

    google_connector.set_spreadsheet(sheet_name)

    builder = PipelineBuilder(google_connector)
    inclusion = builder.build()

    run_key = (builder.pipeline_hash, float(patient_fraction.value))
    if get_pipeline_hash() == run_key:
        mo.output.append(mo.md("pipeline déjà exécutée, pas de recalcul nécessaire"))
    else:
        data.reset()

        n_steps = len(inclusion.steps_names)
        with mo.status.progress_bar(
            total=n_steps, title="inclusion ...", subtitle=""
        ) as _bar:
            for step_name, n in inclusion.iter_run(data):
                time.sleep(0.5)
                _bar.update(
                    increment=1,
                    subtitle=f"bloc {step_name} : {n} patients",
                )

        inclusion.graph("graph")
        url = google_connector.upload_file(
            Path("graph.png"), upload_name=f"{sheet_name}.png"
        )

        # Run was successful, we store the hash and url:
        set_pipeline_hash(run_key)
        set_flowchart_url(url)

    set_success_pipeline(True)
    print("NEW HASH", get_pipeline_hash())
    return (
        builder,
        get_success_descriptive,
        get_success_pipeline,
        inclusion,
        set_success_descriptive,
        time,
    )


@app.cell
def _(
    builder,
    data,
    get_flowchart_url,
    get_success_pipeline,
    google_connector,
    inclusion,
    mo,
    set_success_descriptive,
    time,
):

    mo.stop(
        not get_success_pipeline(),
        mo.md("pipeline non exécutée, pas de tableau descriptif disponible"),
    )

    descriptive = builder.build_descriptive(
        data=data,
        inclusion_pipeline=inclusion,
    )

    n_rows = len(descriptive.rows)

    with mo.status.progress_bar(
        total=n_rows, title="tableau descriptif ...", subtitle=""
    ) as _bar:
        for row, _ in zip(descriptive.rows, descriptive.run_iter(data)):
            time.sleep(0.5)
            _bar.update(
                increment=1,
                subtitle=f"variable: {row['display_name']}",
            )

    stats = descriptive.format_stats(descriptive.stats)
    descriptive.upload_stats(stats)

    set_success_descriptive(True)

    mo.vstack(
        [
            mo.md(f"""
    **pipeline terminée**
    * Tableau descriptif [dispo plus bas](#tableau-descriptif) et sur le [Google Sheet](https://docs.google.com/spreadsheets/d/{google_connector.spreadsheet_key}), onglet "🔒 Results"
    * Flowchart d'inclusion sur le [Google Drive]({get_flowchart_url()})
    """),
            mo.md("### Flowchart d'inclusion"),
            mo.image(src="graph.png"),
            mo.md("### Tableau descriptif"),
            mo.ui.table(stats, label="Statistiques descriptives", page_size=100),
        ]
    )
    return


@app.cell
def _(get_success_descriptive, inclusion, mo):
    mo.stop(not get_success_descriptive())

    import polars as pl
    import polars_permutation as pp

    AVAILABLE_STEPS = list(inclusion.steps_names.keys())

    def get_patient_list(
        data, step_name: str, shuffling_key: str | None
    ) -> pl.DataFrame:
        if step_name not in AVAILABLE_STEPS:
            raise ValueError(f"step_name {step_name} not found in data.all_results")
        df = (
            data.all_results[step_name]["post"]
            .filter(pl.col(step_name))
            .select("patient_id")
        )

        patients = data.get_table("patient").select("patient_id", "patient_identifier")
        if not shuffling_key:
            return df.join(patients, on="patient_id", how="inner").select(
                shuffled_patient_id="patient_id",
                patient_identifier="patient_identifier",
            )

        df_ids = pl.select(
            pl.int_range(0, 1_000_000, eager=False).alias(
                "final_patient_id"
            )  # 1M here represents the upper bound of max(patient_id) in the original patient table
        ).with_columns(
            patient_id=pp.feistel_permute(
                pl.col("final_patient_id"),
                n=100_000_000,
                seed=int(
                    shuffling_key
                ),  # n here should be identical to the `n` used in the ETL process
            )
        )
        df_ids = df_ids.join(patients, on="patient_id", how="inner")
        df = df.join(df_ids, on="patient_id", how="inner")
        return df.select(
            patient_id="final_patient_id",
            shuffled_patient_id="patient_id",
            patient_identifier="patient_identifier",
        )

    step_dropdown = mo.ui.dropdown(
        options=AVAILABLE_STEPS,
        value=AVAILABLE_STEPS[0] if AVAILABLE_STEPS else None,
        label="choisir l'étape",
    )

    shuffle_key_input = mo.ui.text(
        label="clé de permutation des ID patients (1Password)",
        placeholder="optionnel",
    )
    return get_patient_list, shuffle_key_input, step_dropdown


@app.cell
def _(data, get_patient_list, mo, shuffle_key_input, step_dropdown):
    mo.stop(not step_dropdown.value)

    def _make_csv():
        return (
            get_patient_list(
                data, step_dropdown.value, shuffling_key=shuffle_key_input.value
            )
            .write_csv()
            .encode("utf-8")
        )

    _download = mo.download(
        data=_make_csv,
        filename=f"patients.csv",
        mimetype="text/csv",
        label="télécharger la liste des patients (CSV)",
    )

    mo.vstack(
        [
            mo.md("### Liste de patients"),
            step_dropdown,
            shuffle_key_input,
            _download,
        ]
    )
    return


@app.cell
def _(Path, get_success_descriptive, inclusion, mo):
    mo.stop(not get_success_descriptive())

    cohort_step_dropdown = mo.ui.dropdown(
        options=list(inclusion.steps_names.keys()),
        label="choisir l'étape",
    )
    cohort_parent_browser = mo.ui.file_browser(
        initial_path=Path.home(),
        selection_mode="directory",
        multiple=False,
        label="choisir le dossier local où créer la cohorte",
    )
    cohort_name_input = mo.ui.text(
        label="nom du dossier de la cohorte",
        placeholder="<google sheet>_<étape>",
    )
    save_cohort_button = mo.ui.run_button(
        label="sauvegarder la cohorte",
        tooltip="écrit toutes les tables, restreintes aux patients de l'étape",
    )

    mo.vstack(
        [
            mo.md("### Sauvegarder une cohorte"),
            cohort_step_dropdown,
            cohort_parent_browser,
            cohort_name_input,
            save_cohort_button,
        ]
    )
    return (
        cohort_name_input,
        cohort_parent_browser,
        cohort_step_dropdown,
        save_cohort_button,
    )


@app.cell
def _(
    cohort_name_input,
    cohort_parent_browser,
    cohort_step_dropdown,
    data,
    mo,
    save_cohort_button,
    sheet_name,
):
    mo.stop(not save_cohort_button.value)
    mo.stop(
        not (cohort_step_dropdown.value and cohort_parent_browser.value),
        mo.md("choisir l'étape et le dossier local pour sauvegarder la cohorte"),
    )

    cohort_name = (
        cohort_name_input.value.strip() or f"{sheet_name}_{cohort_step_dropdown.value}"
    )
    cohort_dir = cohort_parent_browser.path(0) / cohort_name

    with mo.status.spinner(title=f"sauvegarde de la cohorte dans {cohort_dir} ..."):
        data.save_cohort(cohort_dir, cohort_step_dropdown.value)

    mo.md(f"**Cohorte sauvegardée** dans `{cohort_dir}`")
    return


if __name__ == "__main__":
    app.run()
