import ssl
import paho.mqtt.client as mqtt

CA_FILE = "certs/bambu_ca.pem"


def make_ssl_context():
    """TLS settings that trust only Bambu Lab's certificate authority."""
    context = ssl.create_default_context(cafile=CA_FILE)
    # Python 3.13+ rejects Bambu's CA for missing one optional field.
    # This relaxes only that rule; the signature and name are still checked.
    context.verify_flags &= ~ssl.VERIFY_X509_STRICT
    return context


class BambuClient(mqtt.Client):
    """An MQTT client that checks the printer's certificate against its serial number."""

    def __init__(self, serial, *args, **kwargs):
        super().__init__(*args, **kwargs)   # set up everything a normal Client has
        self.serial = serial

    def _ssl_wrap_socket(self, tcp_sock):
        # paho checks the certificate against self._host (the IP address).
        # Swap in the serial number just for this check, then put the IP back.
        real_host = self._host
        self._host = self.serial
        try:
            return super()._ssl_wrap_socket(tcp_sock)
        finally:
            self._host = real_host