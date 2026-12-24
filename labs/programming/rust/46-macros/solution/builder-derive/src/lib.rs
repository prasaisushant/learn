use proc_macro::TokenStream;
use proc_macro2::TokenStream as Tokens;
use quote::{format_ident, quote};
use syn::{Data, DeriveInput, Error, Fields, parse_macro_input};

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
    let vis = &input.vis;
    let Data::Struct(data) = &input.data else {
        return Err(Error::new_spanned(name, "Builder works only for structs"));
    };
    let Fields::Named(fields) = &data.fields else {
        return Err(Error::new_spanned(name, "Builder needs fields with names"));
    };

    let builder = format_ident!("{name}Builder");
    let (mut places, mut setters, mut values) = (Vec::new(), Vec::new(), Vec::new());
    for field in &fields.named {
        let ident = field.ident.as_ref().expect("named fields have a name");
        let ty = &field.ty;
        let missing = format!("the field `{ident}` is missing");
        places.push(quote! { #ident: ::std::option::Option<#ty> });
        setters.push(quote! {
            #vis fn #ident(mut self, value: impl ::std::convert::Into<#ty>) -> Self {
                self.#ident = ::std::option::Option::Some(value.into());
                self
            }
        });
        values.push(quote! { #ident: self.#ident.ok_or(#missing)? });
    }

    Ok(quote! {
        #[derive(Default)]
        #vis struct #builder { #(#places),* }

        impl #name {
            #vis fn builder() -> #builder {
                <#builder as ::std::default::Default>::default()
            }
        }

        impl #builder {
            #(#setters)*

            #vis fn build(self) -> ::std::result::Result<#name, &'static str> {
                ::std::result::Result::Ok(#name { #(#values),* })
            }
        }
    })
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
