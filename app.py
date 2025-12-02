from sanic import Sanic
from routes.http import bp_http
from routes.ws import bp_websocket
from config.logger import logging_init
from services.websocket.heartbeat import start_heartbeat_monitor, stop_heartbeat_monitor


logging_init()
app = Sanic("device-control")
app.config.FALLBACK_ERROR_FORMAT = "json"
app.blueprint(bp_http)
app.blueprint(bp_websocket)

@app.listener('before_server_start')
async def before_start(mapp):
    await start_heartbeat_monitor(mapp)


@app.listener('after_server_stop')
async def after_stop(mapp):
    await stop_heartbeat_monitor(mapp)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, single_process=True)
