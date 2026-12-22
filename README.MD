# Qfqq


# Serveur

## Tools

### Email Sending

QFQQ uses Brevo to send transactional emails. The free plan allows up to 300 emails per day.

https://app.brevo.com/profile/information

### Flask CLI Commands

To run the server locally:
```text
flask run
```

Other possible commands:
Run these commands from the `server` directory. List registered commands with:

```text
flask --app flaskr --help
```

Available application commands:

- `create-db` — create/reset the database schema. **This drops existing tables and their data.**
- `migrate-db` — apply database migrations.
- `mock-db` — populate the database with sample users and organization data.
- `set-org-paying <org_id> true|false` — set an organization's paying status.

For example, to mark organization `123` as paying:

```shell
flask --app flaskr set-org-paying 123 true
```

### Prod Backend Commands

#### Update to a new version
Run these commands from the qfqq/server folder

1. Clone the latest changes:
    ```
    sudo git pull
    ```

2. Stop the systemctl service:
    ```
    sudo systemctl stop qfqq
    ```

3. Update the environment variable if needed:

    Write the env variable in the .env file
    ```
    sudo nano /etc/qfqq/qfqq.env
    ```
    Then to save and close
    ```
    Ctrl+s, Ctrl+x
    ```

4. Update the database if needed:
    ```
    source venv/bin/activate
    (
        set -a
        . /etc/qfqq/qfqq.env || exit 1
        set +a
        flask migrate-db
    )
    ```

5. Restart the systemctl service:
    ```
    sudo systemctl start qfqq
    ```

#### Setup the environment variable

1. Create the file in the etc folder:
    ```
    sudo mkdir -p /etc/qfqq
    sudo nano /etc/qfqq/qfqq.env
    ```
    Write the different environment variables into the file and save it.

2. Set the file permissions:

    ```
    sudo chown root:ubuntu /etc/qfqq/qfqq.env
    sudo chmod 640 /etc/qfqq/qfqq.env
    ```

#### Setup the systemd service
1. Copy the service file from the repo into etc/:
    ```bash
    sudo cp /home/ubuntu/qfqq/server/qfqq.service /etc/systemd/system/qfqq.service
    ```

2. Give execution access to the start script:
    ```
    sudo chmod +x /home/ubuntu/qfqq/server/start.sh
    ```

3. Reload systemd:
    ```
    sudo systemctl daemon-reload
    ```

4. Enable the qfqq service:
    ```
    sudo systemctl enable --now qfqq
    ```


#### Start the server

0. Allow python to bind to the 443 port:
    ```bash
    sudo setcap 'cap_net_bind_service=+ep' "$(readlink -f /usr/bin/python3)"
    ```

    Verify that the permission was granted
    ```bash
    getcap "$(readlink -f /usr/bin/python3)"
    ```

    expected output:
    `/usr/bin/python3.12 cap_net_bind_service=ep`

1. Launch the bash start.sh script to launch the server
    ```
    start.sh
    ```

#### Renew the certificate

1. Check the current certificates:

   ```bash
   sudo certbot certificates
   ```

2. Temporarily allow inbound HTTP traffic on port 80 in the AWS security group. Certbot needs to reach the backend over HTTP to verify the certificate.

3. Renew the certificate:

   ```bash
   sudo certbot renew --cert-name quifaitquoiquand.com
   ```


# Client
Commande pour run le client:
`flutter run -d windows --dart-define-from-file=env/dev.json`

## Deploy admin client

Create a Netlify site and add the GitHub Actions repository secrets
`NETLIFY_AUTH_TOKEN` (a Netlify personal access token with access to the site)
and `NETLIFY_SITE_ID` (the site's ID). In GitHub, open **Actions → Deploy admin
to Netlify → Run workflow** and select the branch to deploy. This publishes
the production build directly to the live site.

The admin client's Netlify redirects proxy its API requests to
`https://quifaitquoiquand.com` and serve the app for client-side routes.
If the Netlify site is connected to Git, disable automatic production deploys
in Netlify if deployments should occur only through this workflow.

## Build iOS

### Building locally

Le build iOS doit être créé sur macOS avec Xcode installé. Avant le premier build,
ouvrez `client/ios/Runner.xcworkspace` dans Xcode, sélectionnez la cible **Runner**,
puis configurez **Signing & Capabilities** avec votre équipe Apple Developer et le
Bundle Identifier de l'application.

La version et le numéro de build sont définis dans `client/pubspec.yaml`
Incrémentez le numéro après le `+` pour chaque nouvelle soumission à App Store Connect.
```sh
flutter build ipa --release --dart-define-from-file=env/prod.json
```

### Via github actions

Le workflow manuel **iOS TestFlight** construit une IPA Flutter en mode release, le signe et l'envoie à App Store Connect.

Make sure the `version` is up to date in the `pubspec.yaml`
Make sure that the secret containing the prod.json values is up to date.

## Build Windows

### Building locally

Make sure the `msix_version` and the `version` is up to date in the `pubspec.yaml`
```
flutter pub get
flutter build windows --release --dart-define-from-file=env/prod.json
dart run msix:create
```

## Build Android

Need to make sure the key is already set up

```
flutter build appbundle --release --dart-define-from-file=env/prod.json
```