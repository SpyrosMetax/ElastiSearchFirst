import os
from elasticsearch import Elasticsearch
import bibtexparser
import os

#Εδω μπορώ να αλλάξω το αρχείο από το οποίο παίρνουμε τις πληροφορίες απλά και ωραία
BIB_FILE = "DIT-UoP publications.bib"

INDEX_NAME = "pulp"


################################# FUNCTIONS #######################

### Parsing ###

def parser(bib_file,new):

    print(".")
    with open(bib_file, encoding="utf-8") as file:
        library = bibtexparser.load(file)


    print("..")

    mapping = {
        "settings":{
            "analysis": {
                "analyzer": {
                    "my_analyzer": {
                        "type": "custom",
                        "tokenizer": "standard",
                        "filter": [
                            "lowercase",
                            "stop",
                            "porter_stem"
                        ]
                    }
                }
            }
        },
        "mappings":{
            "properties":{
                "author":{
                    "type": "text",
                    "analyzer": "my_analyzer"#αποκλοίει stop words, case folding, stemming
                },
                "title":{
                    "type": "text",
                    "analyzer": "my_analyzer"
                },
                "booktitle":{
                    "type": "text",
                    "analyzer": "my_analyzer"
                },
                "journal":{
                    "type": "text",
                    "analyzer": "my_analyzer"
                },
                "year": {
                    "type": "keyword"
                },
                "doi": {
                    "type": "keyword"
                },
                "biburl": {
                    "type": "keyword"
                }
            }
        }
    }


    if new: 
        print("deleting existing index")
        if client.indices.exists(index=INDEX_NAME):
            client.indices.delete(index=INDEX_NAME)
    if not client.indices.exists(index=INDEX_NAME):
        client.indices.create(index=INDEX_NAME,body=mapping)

    print("Parsing ")
    print("...")


    for entry in library.entries:
        document_data = {
                    "author": entry.get("author",""),
                    "title": entry.get("title",""),
                    "booktitle": entry.get("booktitle",""),
                    "journal": entry.get("journal",""),
                    "year": entry.get("year",""),
                    "doi": entry.get("doi",""),
                    "biburl": entry.get("biburl","")
        }

        docid = document_data["doi"]

        if not docid:
            docid = entry.get("ID","")

        client.index(
                    index=INDEX_NAME,
                    id=docid,
                    document=document_data,
        )

    # printing the client info
    print("Successful")


### Deleting ###

def delete_entry(what,query):
    print(".")
    deleted = client.delete_by_query(
        index = INDEX_NAME,
        query={
            "match": {
                what: query
            }
        }
    )
    print("Deleted: ",deleted["deleted"])


def deleteAll(index_name): 
    print(".")
    if client.indices.exists(index=index_name):
        print("..")
        client.indices.delete(index=index_name)
        print("Successful")
    else :
        print("..")
        print("Index not Found")

    



#################### MAIN ##################

# πληροφορίες σύνδεσης,
#ΣΗΜΕΙΩΣΗ, το cert πρέπει να βρίσκεται στην ίδιο φάκελο με τον κώδικα αυτόν
#Αλλιώς να βάλω μονοπάτι στο ca_certs = "/path_to/http_ca.crt"

if os.path.exists("http_ca.crt"):
    ELASTIC_PSW = input("Enter Elasticsearch password: ")
else:
    print("Please, make sure the certificate \"http_ca.crt\" exists and is in:\n",os.getcwd())
    exit()

client = Elasticsearch(
    "https://localhost:9200",
    ca_certs="http_ca.crt",
    basic_auth=("elastic",ELASTIC_PSW),
    request_timeout=60
)

while True:
    print ("## MENU ##")
    option = input("1. Exit\n2. Default parser\n3. Parse from custom file\n4. Delete entry\n5. Delete Database\n") 
    if option == "1":
        break

    elif option == "2":
        parser(BIB_FILE,True)

    elif option == "3":
        print("Make Sure file is in directory:\n",os.getcwd())
        file_name = input("file name: ")
        if os.path.exists(file_name):
            question = "null"

            ### Asking if we want to delete previous data
            while True:
                question = input("Wanna delete previous data? (yes/no)\n")
                question = question.casefold()
                if question == "yes" or question == "no" or question == "y" or question == "n":
                    break
                else:
                    print("Please type yes, no, y or n")

            ### Checking file exists
            if question == "yes" or question =="y":
                print("Deleting previous...")
                parser(file_name,True)
            else :
                parser(file_name,False)
        else:
            print("File not found.")

    elif option == "4":
        print("\n\nPlease choose:\nDelete via:")
        delete_option = "0"
        while True:
            delete_option = input("1. title\n2. Booktitle\n3. Journal\n4. year\n5. doi\n6. biburl\n")
            if delete_option == "1" or delete_option == "2" or delete_option =="3" or delete_option == "4" or delete_option == "5" or delete_option == "6":
                break
            print("please enter a valid option 1-6")
        correct = "no"
        while True:
            query = input("enter query:\n")
            print("your query is: \n",query)
            correct = input ("corect?(yes/no)\n")
            correct = correct.casefold()
            if correct == "yes" or correct == "y":
                break


        if delete_option == "1":
            delete_entry("title",query)
        elif delete_option == "2":
            delete_entry("booktitle",query)
        elif delete_option == "3":
            delete_entry("journal",query)
        elif delete_option == "4":
            delete_entry("year",query)
        elif delete_option == "5":
            delete_entry("doi",query)
        elif delete_option == "6":
            delete_entry("biburl",query)
        else :
            print("something went wrong")
            break

    elif option == "5":
        sure = input("Are you sure?(yes/no)\n")
        sure = sure.casefold()
        if sure == "yes" or sure =="y":
            deleteAll(INDEX_NAME)
        else : 
            print("Doing nothing!")

    