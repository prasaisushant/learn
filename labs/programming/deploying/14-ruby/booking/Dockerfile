FROM ruby:4.0 AS build
WORKDIR /app
ENV BUNDLE_DEPLOYMENT=1 BUNDLE_WITHOUT=development BUNDLE_PATH=/gems
COPY Gemfile Gemfile.lock ./
RUN bundle install

FROM ruby:4.0-slim
WORKDIR /app
ENV RAILS_ENV=production BUNDLE_DEPLOYMENT=1 BUNDLE_WITHOUT=development BUNDLE_PATH=/gems
RUN useradd --create-home rails
COPY --from=build /gems /gems
COPY . .
USER rails
EXPOSE 3000
CMD ["bundle", "exec", "puma", "-C", "config/puma.rb"]
