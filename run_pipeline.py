from pathlib import Path

from src.build_phonepe_project import main
from src.build_submission_notebooks import rebuild_notebooks


if __name__ == "__main__":
    project_dir = Path("/Users/sanjay/Documents/New project/Phone_pe")
    pulse_dir = project_dir / "pulse" / "data"
    processed_dir = project_dir / "output" / "processed"

    if pulse_dir.exists():
        main()
    elif not processed_dir.exists():
        raise FileNotFoundError(
            "Neither raw pulse data nor processed outputs are available. "
            "Clone the dataset first: git clone https://github.com/PhonePe/pulse.git "
            f'"{project_dir / "pulse"}"'
        )
    else:
        print("Raw pulse dataset not present. Reusing existing processed outputs to refresh notebooks.")

    rebuild_notebooks()
