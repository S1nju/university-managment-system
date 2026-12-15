FROM ghcr.io/deploily/deploily-odoo:18.0

USER root
RUN pip3 install --no-cache-dir --break-system-packages tweepy requests_oauthlib
USER odoo

COPY src /mnt/extra-addons

ENTRYPOINT [ "/entrypoint.sh", "odoo" ]
