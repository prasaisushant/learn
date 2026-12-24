use proc_macro::TokenStream;
use proc_macro2::TokenStream as Tokens;
use syn::{DeriveInput, Error, parse_macro_input};

/// `#[derive(Builder)]` on `struct Order { ... }` makes `OrderBuilder` and `Order::builder()`.
#[proc_macro_derive(Builder)]
pub fn derive_builder(input: TokenStream) -> TokenStream {
    let input = parse_macro_input!(input as DeriveInput);
    expand(input)
        .unwrap_or_else(Error::into_compile_error)
        .into()
}

fn expand(input: DeriveInput) -> syn::Result<Tokens> {
    let name = &input.ident;
    // TODO: 1. Get the fields out of `input.data`, or give a good message.
    //       2. For each field: a place in the builder, a method, a value for `build`.
    //       3. Put everything together with `quote!`.
    Err(Error::new_spanned(name, "TODO"))
}

#[cfg(test)]
mod tests {
    use super::expand;

    fn message(code: &str) -> String {
        expand(syn::parse_str(code).unwrap())
            .unwrap_err()
            .to_string()
    }

    #[test]
    fn good_messages() {
        assert_eq!(
            message("enum State { Open }"),
            "Builder works only for structs"
        );
        assert_eq!(
            message("struct Cents(u32);"),
            "Builder needs fields with names"
        );
    }
}
