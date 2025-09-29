from gradio_client import Client
c = Client("Rahul4506/asr_space")  # or full .hf.space URL
print(c.view_api())  # should print your API endpoints instead of error
