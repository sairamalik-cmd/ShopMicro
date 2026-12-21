from locust import HttpUser, task, between

class ShopUser(HttpUser):
    wait_time = between(0.5, 1.5)

    @task(5)
    def products(self):
        self.client.get("/products")

    @task(3)
    def compute(self):
        self.client.get("/compute?n=200000")
