# Azure prerequisites to run FDPLA

## .env

> `.env` file is required in the same directory as `manage.py`.

example file content:
```txt
PythonEncryptionKey="<>"
AZURE_CLIENT_ID="<>"
AZURE_CLIENT_SECRET="<>"
AZURE_TENANT_ID="<>"
SECRET_KEY="<>"
ENVIRONMENT="nx-_.pg.com"
```

## Key Vault

> All secrets are stored in the same keyvault (kv-)`mdauto`.
> It is hardcoded in `MD_Load_Key.py` and `config.py`.

### Secrets:

#### NX-CREDS 
> This secret is the same for all environments. 
```json
{
  "server": "am-use1-db-or-lims-dev-1.chttpy0ujv2p.us-east-1.rds.amazonaws.com",
  "port": "<port>",
  "sid": "<sid>",
  "password": "<password>",
  "login_password": "<login_password>"
}
```

#### MSSQL-env

> Replace `env` with one of: `DEV`,`Q`, `MDPS`.

```json
{
  'server': 'server_name', 
  'database': 'database_name', 
  'user_azw': 'username', 
  'password_azw': 'userpassword', 
  'redirect_url': 'redirect_url'
}
```
redirect_url is one of the following:
- (dev) http://azw-nxautomwind.np-cloud-pg.com:4200
- (qa) http://azw-nxautomwinq.np-cloud-pg.com:4200
- (mdps) http://azw-nxautomwin.np-cloud-pg.com:4200

#### NEXUS-env

> Replace `env` with one of: `D`, `QA`, `MDPS`.

```json
{
  "server": "hostname", 
  "port": "port", 
  "sid": "sid", 
  "url": "https://nx-<tag>.pg.com/labvantage/rest", 
  "user": "user", 
  "password": "password", 
  "tag": '<tag>', 
  "token": 'Token <token>'
}
```
Replace tag with on of the following:
- d
- q
- m

Replace <token> with a labvantage token.

> Remember! The token value must contain a trailing `'Token '`.

#### storage
>`storage` is shared between all environments at the moment. It
> should be changed along with the Storage Accounts.

```json
{
    "sa_account": "account_name",
    "sa_account_key": "account_key"
}
```

## Storage Account

> It is planned to have 3 storage accounts, but at the moment 
> there is only one, shared between all environments.
> It is hardcoded in the `MD_Load_Key.py`
> as `fpdlasadev`.

Following containers are required:

 - `certs` — holds X.509 certificates used for signature validation
   - **PingID signing certificate** must be uploaded here as a PEM file.
     The default blob name is `ping-signing.pem`; override with the
     `PING_CERT_BLOB` environment variable / `.env` key.
 - `cmtinput`
 - `input`
 - `loadtemplates`
 - `log`
 - `output`