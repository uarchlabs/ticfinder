#export PACINO="$(realpath ../pacino)"
#export WRITING_SAMPLES="$(realpath ../../writing_samples)"
#if python3 -c 'import spacy' 2>/dev/null; then
#  export SPACY_INSTALLED="yes"
#else
#  export SPACY_INSTALLED="no"
#fi
#export CLAUDE_CODE_MAX_OUTPUT_TOKENS=64000
#export PYTHONWARNINGS="ignore::FutureWarning:torch.jit._script"

export PACINO="$(realpath ../pacino)"
export WRITING_SAMPLES="$(realpath ../../writing_samples)"

if python3 -c 'import importlib.util, sys; sys.exit(0 if importlib.util.find_spec("spacy") else 1)'; then
  export SPACY_INSTALLED="yes"
else
  export SPACY_INSTALLED="no"
fi

export CLAUDE_CODE_MAX_OUTPUT_TOKENS=64000
export PYTHONWARNINGS="ignore::FutureWarning:torch.jit._script"

