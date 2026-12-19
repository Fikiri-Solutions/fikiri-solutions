"""Offline smoke entrypoint. Requires SDK installed in worker environment.
Not a verified Windmill deployment or persistent production workflow.
"""
def main():
    from fikiri_automation.lab import main as lab
    lab()
    return {'mode':'synthetic','production_approved':False}
