# kinetic-unfolder
Unfold a bulletin document into a powerpoint given source files


# Install
python -m venv .venv
source .venv/bin/activate

pip install -r bulletin_app/requirements.txt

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
```

Legacy .doc and .ppt conversion requires LibreOffice (soffice on PATH).
