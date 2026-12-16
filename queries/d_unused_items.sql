SELECT i.item_id, i.title, i.category
FROM dim_item AS i
ANTI JOIN fact_event AS f USING (item_id)
ORDER BY i.item_id;
