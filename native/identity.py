HELPER_VERSION = '1.0.1'
EXTENSION_ID = 'nipgmlnopgegjboebcefleogfhdieeci'
CHROME_STORE_EXTENSION_ID = 'achblabecohkjkaonehondnlhalmcgll'
EDGE_STORE_EXTENSION_ID = 'ccnpkmopkhokbphefelldmaekjlpnaij'

EXTENSION_ORIGINS = tuple(
    f'chrome-extension://{extension_id}/'
    for extension_id in (EXTENSION_ID, CHROME_STORE_EXTENSION_ID, EDGE_STORE_EXTENSION_ID)
)
