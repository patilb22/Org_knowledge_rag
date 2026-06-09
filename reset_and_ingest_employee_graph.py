import os

from dotenv import load_dotenv
from neo4j import GraphDatabase

from employee_graph_sample import employee_graph_data


OLD_VECTOR_INDEX = "project_chunks"


def get_neo4j_driver():
    load_dotenv()

    uri = os.getenv("NEO4J_URI")
    username = os.getenv("NEO4J_USERNAME")
    password = os.getenv("NEO4J_PASSWORD")

    if not uri or not username or not password:
        raise ValueError(
            "Missing Neo4j credentials. Set NEO4J_URI, NEO4J_USERNAME, and "
            "NEO4J_PASSWORD in your .env file."
        )

    return GraphDatabase.driver(uri, auth=(username, password))


def clear_previous_graph_rag_data(driver):
    """Remove the sample graph created by graph_rag.ipynb."""
    with driver.session() as session:
        session.run(f"DROP INDEX {OLD_VECTOR_INDEX} IF EXISTS")

        session.run(
            """
            MATCH (n)
            WHERE n:Candidate
               OR n:Company
               OR n:Role
               OR n:Skill
               OR n:Chunk
               OR n:Person
               OR n:Project
               OR n:Document
               OR n:Decision
            DETACH DELETE n
            """
        )

    print("Deleted previous GraphRAG sample nodes and old vector index.")


def setup_employee_constraints(driver):
    with driver.session() as session:
        session.run(
            "CREATE CONSTRAINT person_id IF NOT EXISTS "
            "FOR (p:Person) REQUIRE p.personId IS UNIQUE"
        )
        session.run(
            "CREATE CONSTRAINT project_id IF NOT EXISTS "
            "FOR (p:Project) REQUIRE p.projectId IS UNIQUE"
        )
        session.run(
            "CREATE CONSTRAINT document_id IF NOT EXISTS "
            "FOR (d:Document) REQUIRE d.documentId IS UNIQUE"
        )
        session.run(
            "CREATE CONSTRAINT decision_id IF NOT EXISTS "
            "FOR (d:Decision) REQUIRE d.decisionId IS UNIQUE"
        )
        session.run(
            "CREATE CONSTRAINT skill_name IF NOT EXISTS "
            "FOR (s:Skill) REQUIRE s.name IS UNIQUE"
        )

    print("Employee graph constraints are set.")


def ingest_employee_graph(driver, data):
    with driver.session() as session:
        for project in data["projects"]:
            session.run(
                """
                MERGE (p:Project {projectId: $project_id})
                SET p.name = $name,
                    p.summary = $summary
                """,
                **project,
            )

        for person in data["people"]:
            session.run(
                """
                MERGE (p:Person {personId: $person_id})
                SET p.name = $name

                WITH p
                UNWIND $skills AS skill_name
                MERGE (s:Skill {name: skill_name})
                MERGE (p)-[:HAS_SKILL]->(s)
                """,
                person_id=person["person_id"],
                name=person["name"],
                skills=person["skills"],
            )

            session.run(
                """
                MATCH (p:Person {personId: $person_id})
                UNWIND $projects AS project_id
                MATCH (prj:Project {projectId: project_id})
                MERGE (p)-[:WORKED_ON]->(prj)
                """,
                person_id=person["person_id"],
                projects=person["projects"],
            )

        for document in data["documents"]:
            session.run(
                """
                MERGE (d:Document {documentId: $document_id})
                SET d.title = $title,
                    d.type = $type,
                    d.text = $text

                WITH d
                MATCH (prj:Project {projectId: $project_id})
                MERGE (d)-[:ABOUT_PROJECT]->(prj)

                WITH d
                UNWIND $authors AS author_id
                MATCH (p:Person {personId: author_id})
                MERGE (p)-[:AUTHORED]->(d)
                """,
                **document,
            )

        for decision in data["decisions"]:
            session.run(
                """
                MERGE (d:Decision {decisionId: $decision_id})
                SET d.title = $title,
                    d.date = date($date),
                    d.outcome = $outcome

                WITH d
                MATCH (prj:Project {projectId: $project_id})
                MERGE (d)-[:ABOUT_PROJECT]->(prj)

                WITH d
                UNWIND $deciders AS decider_id
                MATCH (p:Person {personId: decider_id})
                MERGE (p)-[:MADE_DECISION]->(d)

                WITH d
                UNWIND $related_documents AS document_id
                MATCH (doc:Document {documentId: document_id})
                MERGE (d)-[:SUPPORTED_BY]->(doc)
                """,
                **decision,
            )

    print("Employee graph sample data has been ingested.")


def print_counts(driver):
    with driver.session() as session:
        result = session.run(
            """
            MATCH (n)
            WHERE n:Person
               OR n:Project
               OR n:Document
               OR n:Decision
               OR n:Skill
            RETURN labels(n)[0] AS label, count(*) AS count
            ORDER BY label
            """
        )
        print("\nNode counts:")
        for record in result:
            print(f"- {record['label']}: {record['count']}")


def main():
    driver = get_neo4j_driver()
    try:
        clear_previous_graph_rag_data(driver)
        setup_employee_constraints(driver)
        ingest_employee_graph(driver, employee_graph_data)
        print_counts(driver)
    finally:
        driver.close()


if __name__ == "__main__":
    main()
