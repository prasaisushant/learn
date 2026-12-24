FROM bash:5.3
COPY *.sh /app/
# entry-bad.sh instead of entry.sh shows the ten seconds
ENTRYPOINT ["/app/entry.sh"]
CMD ["--port", "8080"]
