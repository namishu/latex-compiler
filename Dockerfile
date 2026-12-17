FROM debian:forky-slim
LABEL org.opencontainers.image.source="https://github.com/namishu/latex-compiler"
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      python3 fontconfig latexmk texlive-xetex texlive-plain-generic texlive-lang-chinese texlive-latex-extra \
      texlive-fonts-recommended tex-gyre fonts-texgyre texlive-pictures fonts-lmodern \
    && xelatex --version | grep 'TeX Live 2026' \
    && kpsewhich ulem.sty && kpsewhich FandolHei-Regular.otf \
    && kpsewhich texgyreheros-regular.otf \
    && fc-cache -f \
    && rm -rf /var/lib/apt/lists/*
COPY compiler.py /opt/compiler.py
WORKDIR /work
USER 65534:65534
ENTRYPOINT ["python3", "-I", "/opt/compiler.py"]
