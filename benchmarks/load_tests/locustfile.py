from locust import HttpUser, between, task


class AnalyticsUser(HttpUser):
    wait_time = between(0.1, 0.4)

    def on_start(self):
        self.client.headers["X-API-Key"] = "demo-local-key"

    @task(3)
    def revenue(self):
        self.client.get("/revenue?start=2026-07-01&end=2026-12-01")

    @task(2)
    def funnel(self):
        self.client.get("/funnel?start=2026-07-01&end=2026-12-01")

    @task(1)
    def health(self):
        self.client.get("/pipeline/health")
