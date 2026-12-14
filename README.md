# kinetic-unfolder
Unfold a bulletin document into a powerpoint given source files


# Install
python -m venv .venv
source .venv/bin/activate

pip install -r bulletin_app/requirements.txt

// Optionally for tests:
python -m pip install pytest

# Make executable
sudo chmod ug+rwXx ./run.sh

# Run

./run.sh

// runs streamlit run bulletin_app/app.py currently


## Resume development

Start with [HANDOFF.md](HANDOFF.md) for the latest checkpoint and [AGENTS.md](AGENTS.md) for development conventions. The original development conversation is linked in the handoff.

## Testing

With the virtual environment activated:

```sh
python -m pip install pytest
python -m pytest bulletin_app
./test.sh # Simple wrapper
```

Legacy .doc and .ppt conversion requires LibreOffice (soffice on PATH).

GitHub Actions runs the regression suite on pull requests and pushes to main, and supports manual runs from the Actions tab. See `.github/workflows/regression-tests.yml`. The CI suite uses in-memory fixtures and does not require scripture credentials or LibreOffice; legacy file conversion and visual slide layout still need separate smoke tests.
