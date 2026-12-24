FROM perl:5.44-slim
WORKDIR /app
COPY cpanfile .
RUN cpanm --notest --installdeps .
COPY receipts.pl .
USER nobody
CMD ["perl", "receipts.pl"]
