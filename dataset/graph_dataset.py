import os
import json
import random
import time
from typing import List, Dict, Any, Tuple

class GraphDataset:
    """
    Manages loading or generating graph datasets with nodes and relationships.
    Default dataset models a Movie/Actor/Director network with realistic scale-free properties.
    """
    def __init__(self, target_nodes: int = 25000, target_relationships: int = 150000, seed: int = 42):
        self.target_nodes = target_nodes
        self.target_relationships = target_relationships
        self.seed = seed
        self.nodes: List[Dict[str, Any]] = []
        self.relationships: List[Dict[str, Any]] = []

    def generate(self) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Generates a synthetic Movie/Actor graph with exact target node & relationship counts.
        Node Types:
          - Person (Actor / Director)
          - Movie
          - Genre
        Relationships:
          - ACTED_IN (Person -> Movie)
          - DIRECTED (Person -> Movie)
          - IN_GENRE (Movie -> Genre)
        """
        random.seed(self.seed)
        print(f"Generating benchmark graph dataset (~{self.target_nodes:,} nodes, ~{self.target_relationships:,} edges)...")
        start_time = time.time()

        genres_list = ["Action", "Comedy", "Drama", "Sci-Fi", "Thriller", "Horror", "Romance", "Adventure", "Crime", "Animation"]
        genres = [{"id": f"g_{i}", "label": "Genre", "properties": {"name": name}} for i, name in enumerate(genres_list)]
        
        movie_count = int(self.target_nodes * 0.4)
        person_count = self.target_nodes - movie_count - len(genres_list)

        movies = []
        for i in range(movie_count):
            m_id = f"m_{i}"
            year = random.randint(1970, 2025)
            rating = round(random.uniform(4.0, 9.8), 1)
            movies.append({
                "id": m_id,
                "label": "Movie",
                "properties": {
                    "title": f"Movie_{i}",
                    "release_year": year,
                    "rating": rating,
                    "imdb_id": f"tt{1000000 + i}"
                }
            })

        persons = []
        for i in range(person_count):
            p_id = f"p_{i}"
            born = random.randint(1940, 2005)
            persons.append({
                "id": p_id,
                "label": "Person",
                "properties": {
                    "name": f"Person_{i}",
                    "birth_year": born
                }
            })

        self.nodes = genres + movies + persons

        # Generate relationships (Scale-Free Power-Law distribution)
        relationships = []
        rel_id = 0

        # Movie -> Genre
        for m in movies:
            g = random.choice(genres)
            relationships.append({
                "id": f"r_{rel_id}",
                "start_id": m["id"],
                "end_id": g["id"],
                "type": "IN_GENRE",
                "properties": {}
            })
            rel_id += 1

        # Person -> ACTED_IN / DIRECTED -> Movie
        remaining_rels = self.target_relationships - len(relationships)
        
        # Attach popular movies with higher probability (scale-free graph)
        popular_movies = random.sample(movies, k=max(10, int(len(movies) * 0.15)))

        for _ in range(remaining_rels):
            p = random.choice(persons)
            m = random.choice(popular_movies if random.random() < 0.6 else movies)
            rel_type = "DIRECTED" if random.random() < 0.1 else "ACTED_IN"
            
            relationships.append({
                "id": f"r_{rel_id}",
                "start_id": p["id"],
                "end_id": m["id"],
                "type": rel_type,
                "properties": {
                    "role": f"Role_{rel_id}" if rel_type == "ACTED_IN" else "Director"
                }
            })
            rel_id += 1

        self.relationships = relationships
        elapsed = time.time() - start_time
        print(f"Dataset generated successfully in {elapsed:.2f}s! ({len(self.nodes):,} nodes, {len(self.relationships):,} relationships)")
        return self.nodes, self.relationships

    def save_json(self, filepath: str = "dataset/graph_data.json"):
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        data = {
            "metadata": {
                "nodes_count": len(self.nodes),
                "relationships_count": len(self.relationships),
                "source": "IMDb-style Scale-Free Graph Dataset"
            },
            "nodes": self.nodes,
            "relationships": self.relationships
        }
        with open(filepath, "w") as f:
            json.dump(data, f)
        print(f"Saved dataset to {filepath}")
