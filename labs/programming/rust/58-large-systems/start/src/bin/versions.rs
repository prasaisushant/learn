use storm::order::{FirstOrder, read, write};

fn main() -> serde_json::Result<()> {
    let old_text = r#"{"drink":"latte","price":3.5}"#;
    println!("new program reads old text:  {:?}", read(old_text)?);

    let order = read(r#"{"items":[{"drink":"latte","cents":350},{"drink":"croissant","cents":220}]}"#)?;
    for old_readers in [true, false] {
        let text = write(&order, old_readers)?;
        println!("\nwritten: {text}");
        println!(
            "old program reads: {:?}",
            serde_json::from_str::<FirstOrder>(&text).map_err(|e| e.to_string())
        );
        println!("new program reads: {} items", read(&text)?.items.len());
    }
    Ok(())
}
