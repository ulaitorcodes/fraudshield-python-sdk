from fraudshield import Client

client = Client(
    api_key="fs_test_9e832fcaabb0f405a92b5aa7b5eb7b890e271863164da8974480f207d4a7122e", 
    base_url="https://skunk-major-lemming.ngrok-free.app/api/v1",
)

result = client.transactions.analyze(
    user_id="1",
    amount=5000.00,
    currency="USD",
    device_id="dev_1",
    ip_address="102.89.23.14",
    location="Lagos, NG",
    recipient_id="U456",
    merchant_id="m_001",       
    transaction_type="transfer",
    channel="mobile_app",
)

print(result.to_dict())
print("is_blocked:", result.is_blocked)