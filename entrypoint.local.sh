# background process
uvicorn app.main:app --host 127.0.0.1 --port 8000 &

# primary foreground process
exec nginx -e stderr -c /src/nginx.local.conf -g 'daemon off;'