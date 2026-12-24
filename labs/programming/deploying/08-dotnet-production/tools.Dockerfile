FROM mcr.microsoft.com/dotnet/sdk:10.0
RUN for tool in counters dump gcdump stack trace; do dotnet tool install --tool-path /tools dotnet-$tool || exit 1; done
ENV PATH="$PATH:/tools"
