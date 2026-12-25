# Under-canopy registration with bird's-eye-view tree positions (IROS 2024).
# CPU only. Python 3.10 and COLMAP 3.8, as the README asks.
#
#   docker build -t bev-registration:demo .
#
# Data: about 1 GB is fetched out of the authors' 31 GB (no photographs):
#
#   python3 docker/fetch_data.py <data> [andreas] [seasons] [views]
#
# Demo: the authors' command_andreas.py (Opposite Viewpoints, Tables V and VI):
#
#   docker run --rm -v <data>:/data:ro bev-registration:demo
#
# Other experiments: add "seasons" (Tables I, II), "views" (Tables III, IV, VII)
# or several names after the image name. To keep every intermediate file, add
# -u "$(id -u):$(id -g)" -e OUT_DIR=/out -v <empty dir>:/out
FROM python:3.10-slim-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends colmap libgl1 libgomp1 libusb-1.0-0 libx11-6 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/bev_registration
COPY requirements.txt ./
# Only the packages the pipeline imports; their versions come from requirements.txt.
RUN pip install --no-cache-dir -c requirements.txt \
        numpy pandas scipy scikit-learn matplotlib seaborn opencv-python Pillow \
        open3d pycolmap kapture numpy-quaternion shapely networkx transforms3d

COPY Apple-Farm ./Apple-Farm
COPY docker/run_demo.py ./docker/

RUN useradd --create-home --uid 1000 demo \
    && mkdir -p /home/zjw \
    && ln -s /tmp/bev_views /home/zjw/SP

ENV MPLBACKEND=Agg \
    MPLCONFIGDIR=/tmp/matplotlib \
    QT_QPA_PLATFORM=offscreen \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

USER demo
ENTRYPOINT ["python3", "docker/run_demo.py"]
CMD ["andreas"]
