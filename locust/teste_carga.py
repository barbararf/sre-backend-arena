from locust import HttpUser, task, between

class HarryPotterTest(HttpUser):
    wait_time = between(1, 2)

    @task
    def test_health(self):
        self.client.get("/api/health")

    @task
    def get_wizard(self):        
        self.client.get("/api/wizard/Harry%20Potter")