import pickle
from collections import UserDict
from datetime import datetime, timedelta
from functools import wraps


class Field:
    def __init__(self, value):
        self.value = value

    def __str__(self):
        return str(self.value)


class Name(Field):
    def __init__(self, value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Contact name cannot be empty")
        super().__init__(value)


class Phone(Field):
    def __init__(self, value):
        if (
            not isinstance(value, str)
            or len(value) != 10
            or not value.isascii()
            or not value.isdigit()
        ):
            raise ValueError(
                "Phone number must contain exactly 10 digits"
            )
        super().__init__(value)


class Birthday(Field):
    def __init__(self, value):
        try:
            date = datetime.strptime(value, "%d.%m.%Y")

            if date.strftime("%d.%m.%Y") != value:
                raise ValueError

        except (ValueError, TypeError):
            raise ValueError(
                "Invalid date format. Use DD.MM.YYYY"
            )

        super().__init__(value)


class Record:
    def __init__(self, name):
        self.name = Name(name)
        self.phones = []
        self.birthday = None

    def add_phone(self, phone):
        self.phones.append(Phone(phone))

    def remove_phone(self, phone):
        found = self.find_phone(phone)

        if found is None:
            raise ValueError("Phone number not found")

        self.phones.remove(found)

    def edit_phone(self, old_phone, new_phone):
        found = self.find_phone(old_phone)

        if found is None:
            raise ValueError("Phone number not found")

        replacement = Phone(new_phone)
        found.value = replacement.value

    def find_phone(self, phone):
        return next(
            (item for item in self.phones
             if item.value == phone),
            None
        )

    def add_birthday(self, birthday):
        self.birthday = Birthday(birthday)

    def __str__(self):
        phones = "; ".join(
            p.value for p in self.phones
        )

        birthday = (
            self.birthday.value
            if self.birthday
            else "Not specified"
        )

        return (
            f"Contact name: {self.name.value}, "
            f"phones: {phones}, "
            f"birthday: {birthday}"
        )


class AddressBook(UserDict):
    def add_record(self, record):
        self.data[record.name.value] = record

    def find(self, name):
        return self.data.get(name)

    def delete(self, name):
        self.data.pop(name, None)

    def get_upcoming_birthdays(self):
        today = datetime.today().date()
        upcoming = []

        for record in self.data.values():
            if record.birthday is None:
                continue

            birthday = datetime.strptime(
                record.birthday.value,
                "%d.%m.%Y"
            ).date()

            year = today.year

            try:
                birthday_this_year = birthday.replace(
                    year=year
                )
            except ValueError:
                birthday_this_year = birthday.replace(
                    year=year, day=28
                )

            if birthday_this_year < today:
                try:
                    birthday_this_year = birthday.replace(
                        year=year + 1
                    )
                except ValueError:
                    birthday_this_year = birthday.replace(
                        year=year + 1, day=28
                    )

            days_until = (
                birthday_this_year - today
            ).days

            if 0 <= days_until < 7:
                congratulation_date = birthday_this_year

                if congratulation_date.weekday() == 5:
                    congratulation_date += timedelta(days=2)

                elif congratulation_date.weekday() == 6:
                    congratulation_date += timedelta(days=1)

                upcoming.append({
                    "name": record.name.value,
                    "birthday": congratulation_date.strftime(
                        "%d.%m.%Y"
                    )
                })

        return upcoming

    def __str__(self):
        return "\n".join(
            str(record) for record in self.data.values()
        )


# Save address book to a file
def save_data(book, filename="addressbook.pkl"):
    with open(filename, "wb") as file:
        pickle.dump(book, file)


# Load address book from a file
def load_data(filename="addressbook.pkl"):
    try:
        with open(filename, "rb") as file:
            return pickle.load(file)

    except FileNotFoundError:
        return AddressBook()


def input_error(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)

        except ValueError as error:
            return str(error)

        except KeyError:
            return "Contact not found."

        except IndexError:
            return "Please enter the required arguments."

    return wrapper


def parse_input(user_input):
    parts = user_input.strip().split()

    if not parts:
        return "", []

    command = parts[0].lower()
    args = parts[1:]

    return command, args


@input_error
def add_contact(args, book):
    if len(args) != 2:
        raise ValueError("Enter name and phone number.")

    name, phone = args
    record = book.find(name)

    if record is None:
        record = Record(name)
        record.add_phone(phone)
        book.add_record(record)
        return "Contact added."

    record.add_phone(phone)
    return "Contact updated."


@input_error
def change_contact(args, book):
    if len(args) != 3:
        raise ValueError(
            "Enter name, old phone and new phone."
        )

    name, old_phone, new_phone = args
    record = book.find(name)

    if record is None:
        raise KeyError

    record.edit_phone(old_phone, new_phone)

    return "Contact updated."


@input_error
def show_phone(args, book):
    if len(args) != 1:
        raise ValueError("Enter contact name.")

    name = args[0]
    record = book.find(name)

    if record is None:
        raise KeyError

    if not record.phones:
        return "No phone numbers found."

    return "; ".join(
        phone.value for phone in record.phones
    )


@input_error
def show_all(args, book):
    if args:
        raise ValueError("Use the command: all")

    if not book.data:
        return "Address book is empty."

    return str(book)


@input_error
def add_birthday(args, book):
    if len(args) != 2:
        raise ValueError(
            "Enter name and birthday in DD.MM.YYYY format."
        )

    name, birthday = args
    record = book.find(name)

    if record is None:
        raise KeyError

    record.add_birthday(birthday)

    return "Birthday added."


@input_error
def show_birthday(args, book):
    if len(args) != 1:
        raise ValueError("Enter contact name.")

    name = args[0]
    record = book.find(name)

    if record is None:
        raise KeyError

    if record.birthday is None:
        return "Birthday not specified."

    return record.birthday.value


@input_error
def birthdays(args, book):
    if args:
        raise ValueError("Use the command: birthdays")

    upcoming = book.get_upcoming_birthdays()

    if not upcoming:
        return "No upcoming birthdays."

    return "\n".join(
        f"{item['name']}: {item['birthday']}"
        for item in upcoming
    )


@input_error
def hello(args, book):
    if args:
        raise ValueError("Use the command: hello")

    return "How can I help you?"


@input_error
def close(args, book):
    if args:
        raise ValueError("Use close or exit.")

    return "Good bye!"


def main():
    book = load_data()

    print("Welcome to the assistant bot!")

    while True:
        user_input = input("Enter a command: ")
        command, args = parse_input(user_input)

        if command in ["close", "exit"]:
            if args:
                print(close(args, book))
            else:
                save_data(book)
                print(close(args, book))
                break

        elif command == "hello":
            print(hello(args, book))

        elif command == "add":
            print(add_contact(args, book))

        elif command == "change":
            print(change_contact(args, book))

        elif command == "phone":
            print(show_phone(args, book))

        elif command == "all":
            print(show_all(args, book))

        elif command == "add-birthday":
            print(add_birthday(args, book))

        elif command == "show-birthday":
            print(show_birthday(args, book))

        elif command == "birthdays":
            print(birthdays(args, book))

        else:
            print("Invalid command.")


if __name__ == "__main__":
    main()
