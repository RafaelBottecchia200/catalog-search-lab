from app.ranking import fuse, ndcg


def test_cross_ranked_product_rises_and_exact_sku_takes_precedence():
    lexical = [{"sku": "one"}, {"sku": "shared"}]
    semantic = [{"sku": "three"}, {"sku": "shared"}]
    assert fuse(lexical, semantic, "unrelated", 3)[0]["sku"] == "shared"
    exact = fuse(lexical, semantic, "ONE", 3)[0]
    assert exact["sku"] == "one"
    assert exact["sources"] == {"lexical": 1}


def test_metric_rewards_placing_more_relevant_products_first():
    grades = {"a": 3, "b": 2, "c": 1}
    assert ndcg(["a", "b", "c"], grades) == 1.0
    assert ndcg(["b", "a", "c"], grades) < 1.0
    assert ndcg(["unknown"], grades) == 0.0
