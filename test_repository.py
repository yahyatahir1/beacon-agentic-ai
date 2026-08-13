from beacon.data.repository import PortfolioRepository

repository = PortfolioRepository()

result = repository.get_manager_performance(
    quarter="Q4",
    fund="BLE",
)

for manager in result:
    print(manager)
