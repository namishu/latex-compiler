# latex-compiler

Compile a XeLaTeX project into a PDF with TeX Live 2026 and latexmk.
The container reads a directory mounted at `/work` and writes the PDF to standard output.

## Local build

```sh
docker build -t latex-compiler .
TEST_IMAGE=latex-compiler python3 -m unittest discover -s tests -v
```

## Compile

Run from a directory containing `main.tex` and the required source files.
Save the PDF outside the input directory.

```sh
docker run --rm --network=none --read-only --cap-drop=ALL \
  --security-opt=no-new-privileges --pids-limit=64 --memory=2g \
  --tmpfs=/tmp:rw,nosuid,nodev,size=256m \
  -v "$PWD:/work:ro" latex-compiler main.tex > ../result.pdf
```

| Input | Limit |
|---|---|
| Root document | Defaults to `main.tex`. Use ASCII letters, digits, underscores and hyphens with an alphanumeric first character. |
| Files | TEX, CLS, STY, DEF, CFG, PNG, JPG, JPEG and PDF |
| Directory | 512 entries, 32 MiB of source files, no symbolic links |
| Compilation | 60 seconds |
| PDF | 32 MiB |

Check the exit status before using the PDF. A compilation failure returns a JSON error on standard error with the input line when available.

## Isolation

Use a fresh isolated container for each job. Mount only the files needed for that document.
Keep credentials and network access outside the runner. The CLI disables shell escape and latexmk startup files.
Running the Python script directly is intended only for trusted local tests.

## Releases

Pushing a stable `vMAJOR.MINOR.PATCH` tag publishes the tested Linux amd64 image to GHCR with version, commit SHA and latest tags.
