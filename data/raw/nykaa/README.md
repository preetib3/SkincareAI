# Nykaa Beauty Products with Ingredients and Prices: free dataset

A free dataset from [Direct Dataset](https://directdataset.com): 100 skin care, makeup and hair care products sold on Nykaa, India's leading online beauty retailer, spread over 13 categories, with offer price and MRP in rupees, discount, rating, how to use, country of origin and the full ingredient list.

It is a small part of the **Nykaa Beauty Products** dataset, in the same columns, so you can work with real records before you ask for a full edition.

## What is inside

| Table | Rows | What it holds |
|---|---|---|
| `nykaa_products` | 100 | One row per product: name, brand, category, offer price, MRP, discount, rating, number of ratings and reviews, ingredients, how to use, country of origin |
| `nykaa_product_ingredients` | 2,731 | One row per product and ingredient, in the order the list gives them |

The products come from 66 brands, and every one carries its full ingredient list. The two tables join on `product_id`. Each table is supplied as Parquet and as CSV.

## Try it

```sql
-- DuckDB: the most common ingredients in skin care
SELECT lower(i.ingredient) AS ingredient, count(*) AS products
FROM 'nykaa_product_ingredients.parquet' i
JOIN 'nykaa_products.parquet' p USING (product_id)
WHERE p.listing_category LIKE 'Skin%'
GROUP BY 1
ORDER BY products DESC
LIMIT 20;
```

## Columns

| Column | Meaning |
|---|---|
| `product_id`, `sku`, `url` | Nykaa's product number, its SKU and the address of the product page |
| `product_name`, `brand` | Product name and brand |
| `listing_category`, `category_path` | The category the product was listed in, and Nykaa's category trail |
| `price`, `mrp`, `discount_pct`, `currency` | Offer price on the day of capture, the maximum retail price printed on the pack, the discount in percent, and INR |
| `size`, `rating`, `rating_count`, `written_reviews` | The variant shown, average customer rating out of 5, the number of ratings and the number of written reviews |
| `ingredients`, `how_to_use`, `country_of_origin` | The full ingredient list as published, the directions, and the country the product comes from |
| Product ingredients: `position`, `ingredient` | The place of the ingredient in its list, starting at 1, and its name as written |

## The full dataset

A full edition can cover chosen categories or brands, or the whole beauty store, in the same columns, and can be repeated to follow prices and discounts. It is delivered as Parquet, CSV or SQLite.

Details and the full field list: [directdataset.com/datasets/nykaa-beauty-products-ingredients](https://directdataset.com/datasets/nykaa-beauty-products-ingredients).

To ask for a full edition or a cut by category or brand, write to **hello@directdataset.com**.

## Terms

This free dataset is for evaluation. The terms are on the [licensing page](https://directdataset.com/licensing). If you publish work based on it, please credit Direct Dataset; the wording is on the [citation page](https://directdataset.com/cite).

Direct Dataset is an independent provider of public data. It compiled this data from the public Nykaa website and is not affiliated with Nykaa or FSN E-Commerce Ventures.
