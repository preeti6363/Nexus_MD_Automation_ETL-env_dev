import logging
from azure.storage.blob import BlobServiceClient


class AzureLoggingHandler(logging.Handler):
    def __init__(self, account_name, account_key, container_name, blob_name):
        super().__init__()
        account_url = f'https://{account_name}.blob.core.windows.net'
        self.blob_service_client = BlobServiceClient(account_url=account_url,
                                                     credential={"account_name": account_name, "account_key": account_key})
        self.container_name = container_name
        self.blob_name = blob_name
        self.append_blob_client = self.blob_service_client.get_blob_client(container=self.container_name, blob=self.blob_name)

        # Create the container if it does not exist
        container_client = self.blob_service_client.get_container_client(self.container_name)
        if not container_client.exists():
            container_client.create_container()

        # Create the blob if it does not exist
        if not self.append_blob_client.exists():
            self.append_blob_client.create_append_blob()

    def emit(self, record):
        message = self.format(record) + '\n'  # Ensure newline
        try:
            print(f"{self.container_name} {self.blob_name}")
            print(message.encode('utf-8'))
            # self.append_blob_client.append_block(message.encode('utf-8'))
        except Exception as e:
            print(f"Failed to append log to Azure Blob {self.container_name} {self.blob_name}: {e}")


# Example usage
if __name__ == "__main__":
    creds = {'sa_account': 'x',
     'sa_account_key': 'y'}
    account_name = creds['sa_account']
    account_key = creds['sa_account_key']
    container_name = 'log'
    blob_name = 'logs.log'

    logger = logging.getLogger('azure_blob_logger')
    logger.setLevel(logging.INFO)
    azure_handler = AzureLoggingHandler(account_name, account_key, container_name, blob_name)
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    azure_handler.setFormatter(formatter)

    logger.addHandler(azure_handler)

    # Log some messages
    logger.info('This is an informational message.')
    logger.error('This is an error message.')
