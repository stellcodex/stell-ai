FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
RUN mkdir /data && chown 65534:65534 /data
COPY runtime_app/academy.py runtime_app/academy_model.py runtime_app/academy_ledger.py runtime_app/academy_assessment.py runtime_app/academy_control.py runtime_app/academy_curriculum.py runtime_app/academy_foundation.py /app/runtime_app/
COPY academy_runner/ENGINEERING_CURRICULUM.json /app/academy_runner/ENGINEERING_CURRICULUM.json
USER 65534:65534
CMD ["python", "-m", "runtime_app.academy"]
