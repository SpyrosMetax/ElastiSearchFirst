import os
from elasticsearch import Elasticsearch
import bibtexparser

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


### Searching ###

def search (conditions):
    print(".")
    results = client.search(
        index=INDEX_NAME,
            query={
                "bool": {
                    "must":conditions
                }
            }
    )
    return results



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
    option = input("1. Exit\n2. Default parser\n3. Parse from custom file\n4. Delete entry\n5. Delete Database\n6. Search Database\n")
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

    elif option == "6":

        ## αρχικοποιήσεις 
        canceled = False
        conditions = []
        ## To set δεν κρατάει διπλά, όμως είναι σε τυχαία σειρά
        

        
        print("What to search? (one at a time)")
        
        while True:
            fields_to_Search = set()
            search_field = input("1. Title\n2. Booktitle\n3. Journal\n4. year\n5. doi\n6. biburl\n7. Cancel\n")
            if search_field == "1":
                fields_to_Search.add("title")
            elif search_field == "2":
                fields_to_Search.add("booktitle")
            elif search_field == "3":
                fields_to_Search.add("journal")
            elif search_field == "4":
                fields_to_Search.add("year")
            elif search_field == "5":
                fields_to_Search.add("doi")
            elif search_field == "6":
                fields_to_Search.add("biburl")
            elif search_field == "7":
                canceled = True
                break
            else :
                print("Please give a correct option")
        
            
            if search_field == "1" or search_field == "2" or search_field == "3":
                while True:
                    print("Now you can pick another if you want: ")
                    search_field_exact = input("1. Title\n2. Booktitle\n3. Journal\n4. Done\n")
                    if search_field_exact == "4":
                        break
                    if search_field_exact == "1":
                        fields_to_Search.add("title")
                    elif search_field_exact == "2":
                        fields_to_Search.add("booktitle")
                    elif search_field_exact == "3":
                        fields_to_Search.add("journal")
                    else:
                        print("give a valid option")

                ## Now we have a set of the fields the user wants to search, so we continue and
                ## ask question about how to search.
                
                ## of course we turn it into a list first, elastic wants list, set was only to remove duplicates and better memory alocation
                list_fields_to_Search = list(fields_to_Search)

                ## option for search type
                while True:
                    print("Search type: ")
                    search_type = input("1. Vector space\n2. Boolean\n3. Exact Phrase\n")
                    if search_type == "1" or search_type == "2" or search_type == "3":
                        break
                    else:
                        print("give a valid option")

                ## starting radio options for search type
                ## for every option we append into a list, named conditions. 
                ## using a function we can then combine all the conditions.
                if search_type == "1":
                    query = input("Enter query\n")
                    conditions.append({"multi_match":{
                                        "query":query,
                                        "fields":list_fields_to_Search
                                        }
                                    })

                elif search_type == "2":
                    first_query = input("Enter first query:\n")
                    while True:
                        operator = input("1. AND\n2. OR\n3. NOT\n")
                        if operator == "1" or operator == "2" or operator == "3":
                            break
                    second_query = input("Enter second query:\n")
                    first_vector = {"multi_match":{
                                        "query":first_query,
                                        "fields":list_fields_to_Search
                                        }
                                    }
                    second_vector = {"multi_match":{
                                        "query":second_query,
                                        "fields":list_fields_to_Search
                                        }
                                    }
                    if operator == "1":
                        conditions.append({"bool": {
                                "must": [first_vector,second_vector]
                            }
                        }
                        )
                    elif operator == "2":
                        conditions.append({"bool": {
                                "should": [first_vector,second_vector]
                            }
                        }
                        )
                    elif operator == "3":
                        conditions.append({"bool": {
                                "must": [first_vector],
                                "must_not": [second_vector]
                            }
                        }
                        )
                elif search_type == "3":
                    query = input("Enter query (exact match)")
                    conditions.append({
                        "multi_match":{
                                "query":query,
                                "fields":list_fields_to_Search,
                                "type":"phrase"
                            }
                        })
            elif search_field == "4":
                while True:
                    operator = input("1. Before\n2. Exact\n3. After\n(Year selection will be prompted after selection is made)\n")
                    if operator == "1" or operator == "2" or operator == "3":
                        break
                while True:
                    year = input("Year: ")
                    if year.isdigit() and len(year) == 4:
                        break
                    print ("Please provide a valid year")
                if operator == "2":
                    conditions.append({
                        "term":{
                            "year": year
                        }
                    })
                elif operator == "1":
                    conditions.append({
                        "range":{
                            "year":{
                                "lt":year
                            }
                        }
                    })
                elif operator == "3":
                    conditions.append({
                        "range":{
                            "year":{
                                "gt":year
                            }
                        }
                    })
            elif search_field == "5":
                print("CAUTION: The id must be an exact match")
                query = input("Provide the id:\n")
                conditions.append({
                    "term":{
                        "doi":query
                    }
                })
            elif search_field == "6":
                query = input("Enter bibURL verbatim")
                conditions.append({
                    "term":{
                        "biburl":query
                    }
                })


            stopping = input("Want to search another? (y/n)")
            stopping = stopping.casefold()
            if stopping == "yes" or stopping == "y":
                print("Here we go again:\n")
                continue
            elif stopping == "no" or stopping == "n":
                print("Boring, you could ask so many varieties...")
                break
            else:
                print("no an acceptable answer, if you don't want to continue now you can just press 7")

        if not canceled:
            search_result = search(conditions)