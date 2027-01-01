from uuid import uuid4


NETWORKS = (
    ("MTN", "MTN"),
    ("AIRTEL", "Airtel"),
    ("GLO", "Glo"),
    ("T2MOBILE", "T2mobile"),
)

DATA_PLANS = (
    {"id": "MTN-1GB-30D", "network": "MTN", "dataPlan": "1 GB", "dataType": "SME", "validity": "30 days", "amount": "350.00"},
    {"id": "MTN-2GB-30D", "network": "MTN", "dataPlan": "2 GB", "dataType": "SME", "validity": "30 days", "amount": "700.00"},
    {"id": "AIRTEL-1GB-30D", "network": "Airtel", "dataPlan": "1 GB", "dataType": "SME", "validity": "30 days", "amount": "400.00"},
    {"id": "AIRTEL-2GB-30D", "network": "Airtel", "dataPlan": "2 GB", "dataType": "SME", "validity": "30 days", "amount": "800.00"},
    {"id": "GLO-1GB-30D", "network": "Glo", "dataPlan": "1 GB", "dataType": "SME", "validity": "30 days", "amount": "300.00"},
    {"id": "GLO-2GB-30D", "network": "Glo", "dataPlan": "2 GB", "dataType": "SME", "validity": "30 days", "amount": "600.00"},
    {"id": "T2MOBILE-1GB-30D", "network": "T2mobile", "dataPlan": "1 GB", "dataType": "SME", "validity": "30 days", "amount": "350.00"},
)


def get_demo_catalog():
    return {
        "airtime": [{"network": label} for _code, label in NETWORKS],
        "dataPlans": [plan.copy() for plan in DATA_PLANS],
        "cablePlans": [],
        "electricity": [],
        "education": [],
        "rechargePinPlans": [],
    }


def process_demo_purchase(service, network, amount):
    """Return a simulated result; this module never contacts a provider."""
    return {
        "status": "success",
        "provider_reference": f"MOCK-{uuid4().hex[:12].upper()}",
        "response_data": {
            "provider": "local-demo",
            "simulated": True,
            "service": service,
            "network": network,
            "amount": str(amount),
        },
    }
