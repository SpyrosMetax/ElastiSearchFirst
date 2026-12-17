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

def search (conditions,size,connector):
    results = client.search(
        index=INDEX_NAME,
        query={
            "bool": {
                connector:conditions
            }
        },
        size=size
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
    option = option.casefold()
    if option == "1" or option == "exit":
        break

    elif option == "2" or option == "default":
        parser(BIB_FILE,True)

    elif option == "3" or option == "custom":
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

    elif option == "4" or option == "delete":
        print("\n\nPlease choose:\nDelete via:")
        delete_option = "0"
        while True:
            delete_option = input("1. author\n2. title\n3. Booktitle\n4. Journal\n5. year\n6. doi\n7. biburl\n8. Cancel\n")
            if delete_option == "1" or delete_option == "2" or delete_option =="3" or delete_option == "4" or delete_option == "5" or delete_option == "6" or delete_option == "7" or delete_option == "8":
                break
            print("please enter a valid option 1-8")
        correct = "no"
        if delete_option != "8":
            while True:
                query = input("enter query:\n")
                print("your query is: \n",query)
                correct = input ("corect?(yes/no)\n")
                correct = correct.casefold()
                if correct == "yes" or correct == "y":
                    break


        if delete_option == "1":
            delete_entry("author",query)
        elif delete_option == "2":
            delete_option("title",query)
        elif delete_option == "3":
            delete_entry("booktitle",query)
        elif delete_option == "4":
            delete_entry("journal",query)
        elif delete_option == "5":
            delete_entry("year",query)
        elif delete_option == "6":
            delete_entry("doi",query)
        elif delete_option == "7":
            delete_entry("biburl",query)
        elif delete_option == "8":
            print("Okay not deleting anything!")
        else :
            print("something went wrong")
            break

    elif option == "5" or option == "delete database":
        sure = input("Are you sure?(yes/no)\n")
        sure = sure.casefold()
        if sure == "yes" or sure =="y":
            deleteAll(INDEX_NAME)
        else : 
            print("Doing nothing!")

    elif option == "6" or option == "search":

        if client.indices.exists(index=INDEX_NAME):
            
            ## αρχικοποιήσεις 
            canceled = False
            conditions = []
            printing_list = set()
            first = True
            current_query = ""
            i = 0
            connector = "must"
            ## To set δεν κρατάει διπλά, όμως είναι σε τυχαία σειρά
            

            
            print("What to search? (one at a time)")
            while True:
                fields_to_Search = set()
                

                search_field = input("1. Author\n2. Title\n3. Booktitle\n4. Journal\n5. year\n6. doi\n7. biburl\n8. Cancel\n")
                search_field = search_field.casefold()
                if search_field == "1" or search_field == "author":
                    fields_to_Search.add("author")
                elif search_field == "2" or search_field == "title":
                    fields_to_Search.add("title")
                elif search_field == "3" or search_field == "booktitle":
                    fields_to_Search.add("booktitle")
                elif search_field == "4" or search_field == "journal":
                    fields_to_Search.add("journal")
                elif search_field == "5" or search_field == "year":
                    fields_to_Search.add("year")
                elif search_field == "6" or search_field == "doi":
                    fields_to_Search.add("doi")
                elif search_field == "7" or search_field == "biburl":
                    fields_to_Search.add("biburl")
                elif search_field == "8" or search_field == "cancel" or search_field == "exit":
                    canceled = True
                    break
                else :
                    print("Please give a correct option")
            
                
                if search_field == "1" or search_field == "author" or search_field == "2" or search_field == "title" or search_field == "3" or search_field == "booktitle" or search_field == "4" or search_field == "journal":
                    
                    ## Now we have a set of the fields the user wants to search, so we continue and
                    ## ask question about how to search.
                    
                    ## of course we turn it into a list first, elastic wants list, set was only to remove duplicates and better memory alocation
                    list_fields_to_Search = list(fields_to_Search)
                    printing_list.update(fields_to_Search)


                    ## option for search type
                    while True:
                        print("Search type: ")
                        search_type = input("1. Vector space\n2. Boolean\n3. Exact Phrase\n")
                        search_type = search_type.casefold()
                        if search_type == "1" or search_type == "2" or search_type == "3" or search_type == "vector space" or search_type == "boolean" or search_type == "phrase" or search_type == "exact phrase":
                            break
                        else:
                            print("give a valid option")

                    ## starting radio options for search type
                    ## for every option we append into a list, named conditions. 
                    ## using a function we can then combine all the conditions.
                    if search_type == "1" or search_type == "vector space":
                        query = input("Enter query\n")
                        current_query += " " + query
                        conditions.append({"multi_match":{
                                            "query":query,
                                            "fields":list_fields_to_Search
                                            }
                                        })

                    elif search_type == "2" or search_type == "boolean":
                        first_query = input("Enter first query:\n")
                        while True:
                            operator = input("1. AND\n2. OR\n3. NOT\n")
                            operator = operator.casefold()
                            if operator == "1" or operator == "and" or operator == "2" or operator == "or" or operator == "3" or operator == "not":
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
                        if operator == "1" or operator == "and":
                            current_query += " (" + first_query + " AND " + second_query + ")"
                            conditions.append({"bool": {
                                    "must": [first_vector,second_vector]
                                }
                            }
                            )
                        elif operator == "2" or operator == "or":
                            current_query += " (" + first_query + " OR " + second_query + ")"
                            conditions.append({"bool": {
                                    "should": [first_vector,second_vector]
                                }
                            }
                            )
                        elif operator == "3" or operator == "not":
                            current_query += " (" + first_query + " NOT " + second_query + ")"
                            conditions.append({"bool": {
                                    "must": [first_vector],
                                    "must_not": [second_vector]
                                }
                            }
                            )
                    elif search_type == "3" or search_type == "phrase" or search_type == "exact phrase":
                        query = input("Enter query (exact match)\n")
                        current_query += " \""+query+"\""
                        conditions.append({
                            "multi_match":{
                                    "query":query,
                                    "fields":list_fields_to_Search,
                                    "type":"phrase"
                                }
                            })
                elif search_field == "5" or search_field == "year":

                    printing_list.add("year")

                    while True:
                        operator = input("1. Before\n2. Exact\n3. After\n(Year selection will be prompted after selection is made)\n")
                        operator = operator.casefold()
                        if operator == "1" or operator == "before" or operator == "2" or operator == "exact" or operator == "3" or operator == "after":
                            break
                    while True:
                        year = input("Year: ")
                        if year.isdigit() and len(year) == 4:
                            break
                        print ("Please provide a valid year")
                    if operator == "2" or operator == "exact":
                        current_query += " exactly at " + year
                        conditions.append({
                            "term":{
                                "year": year
                            }
                        })
                    elif operator == "1" or operator == "before":
                        current_query += " before "+year
                        conditions.append({
                            "range":{
                                "year":{
                                    "lt":year
                                }
                            }
                        })
                    elif operator == "3" or operator == "after":
                        current_query += " after "+year
                        conditions.append({
                            "range":{
                                "year":{
                                    "gt":year
                                }
                            }
                        })
                elif search_field == "6" or search_field == "doi":
                    printing_list.add("doi")
                    print("CAUTION: The id must be an exact match")
                    query = input("Provide the id:\n")
                    current_query += " doi = \""+query +"\""
                    conditions.append({
                        "term":{
                            "doi":query
                        }
                    })
                elif search_field == "7" or search_field == "biburl":
                    printing_list.add("biburl")
                    query = input("Enter bibURL verbatim:\n")
                    current_query += " bibURL = \""+query +"\""
                    conditions.append({
                        "term":{
                            "biburl":query
                        }
                    })

                i += 1
                print("Current query is: ",current_query)
                stopping = input("Want to search another field? (y/n)")
                stopping = stopping.casefold()
                if stopping == "yes" or stopping == "y":
                    print("How to connect different field searches? ")
                    if first == True:
                        while True:
                            operator = input("1. AND\n2. OR\n3. NOT\n")
                            operator = operator.casefold()
                            if operator == "1" or operator == "and" or operator == "2" or operator == "or" or operator == "3" or operator == "not":
                                break
                        if operator == "1" or operator == "and":
                            current_query_connect = " AND "
                            connector = "must"
                        elif operator == "2" or operator == "or":
                            current_query_connect = " OR "
                            connector = "should"
                    first = False
                    current_query += current_query_connect
                    continue
                elif stopping == "no" or stopping == "n":
                    print("\n")
                    break
                else:
                    print("no an acceptable answer, if you don't want to continue now you can just press 7")

            if not canceled:
                search_result = search(conditions,10,connector)
                print("got %d Hits:" %search_result['hits']['total']['value'])
                if search_result['hits']['total']['value'] != 0:
                    print("How many to show?")
                    while True:
                        try:
                            number = int(input("please enter a valid number from 1-%d\n:\n"%search_result['hits']['total']['value']))
                            if number > 0 and number <= search_result['hits']['total']['value']:
                                break
                        except ValueError:
                            print("Please, only numbers!")

                    search_result = search(conditions,number,connector)
                    i = 1
                    for hit in search_result['hits']['hits']:
                        print("#" + str(i) + ".  Score: %f\n"%hit["_score"])
                        for field in printing_list:
                            print("%s: \n%s\n"%(field,hit["_source"].get(field,"This publications does not have it!")))
                        i += 1

                    while True:
                        operator = input("Want to show info for a specific publication? (y/n)")
                        operator = operator.casefold()
                        if operator == "yes" or operator == "y" or operator == "no" or operator == "n":
                            break
                    if operator == "yes" or operator == "y":
                        print("Which one?")
                        while True:
                            try:
                                number = int(input("please enter a valid number from 1-%d\n:\n"%search_result['hits']['total']['value']))
                                if number > 0 and number <= search_result['hits']['total']['value']:
                                    break
                            except ValueError:
                                print("Please, only numbers!")

                        printing_list_all = ["author","title","booktitle","journal","year","doi","biburl"]
                        i = 1
                        for hit in search_result['hits']['hits']:
                            if i == number:
                                for field in printing_list_all:
                                    print("%s: \n%s\n"%(field,hit["_source"].get(field,"This publications does not have it!")))
                            i += 1

                elif search_result['hits']['total']['value'] == 0:
                    print("Sorry no results")
                else:
                    print("Sorry, something went wrong")
                    break

        else:
            print("Index does not exist")



    elif option == "cls" or option == "clear":
        if os.name == "nt":
            os.system("cls")
        else:
            os.system("clear")

    else :
        print("Please choose one of the following: ")