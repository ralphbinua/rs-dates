from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.dateparse import parse_date
from datetime import datetime
import zipfile
import re
import xml.etree.ElementTree as ET
from decimal import Decimal

from ...models import Member, Restaurant, Dish, Rating, Visit


class Command(BaseCommand):
    help = 'Import data from R&S DATES.xlsx Done Dates sheet'

    def add_arguments(self, parser):
        parser.add_argument('excel_file', type=str, help='Path to the Excel file')

    def handle(self, *args, **options):
        excel_path = options['excel_file']

        # Load shared strings
        z = zipfile.ZipFile(excel_path)
        shared_strings_xml = z.read('xl/sharedStrings.xml').decode('utf-8')
        ss = ET.fromstring(shared_strings_xml)
        shared_strings = []
        for si in ss.findall(
            './/{http://schemas.openxmlformats.org/spreadsheetml/2006/main}si'
        ):
            t = si.find(
                './/{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t'
            )
            if t is not None and t.text:
                shared_strings.append(t.text.strip())

        # Read Done Dates sheet (sheet2) and parse with ElementTree
        sheet2_xml = z.read('xl/worksheets/sheet2.xml').decode('utf-8')
        root = ET.fromstring(sheet2_xml)
        
        # Find sheetData and rows
        sheet_data = root.find(
            './/{http://schemas.openxmlformats.org/spreadsheetml/2006/main}sheetData'
        )
        rows = sheet_data.findall(
            './/{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row'
        )

        self.stdout.write(f"Total rows in Done Dates: {len(rows)}")

        @transaction.atomic
        def import_data():
            created = 0
            updated = 0

            for row in rows:
                row_num = int(row.get('r', 0))
                if row_num < 3:  # Skip header rows 1-2
                    continue

                # Find all cells in this row
                cells = row.findall(
                    './/{http://schemas.openxmlformats.org/spreadsheetml/2006/main}c'
                )
                
                # Extract cell values by column letter
                row_data_map = {}
                for cell in cells:
                    cell_ref = cell.get('r', '')
                    if not cell_ref:
                        continue
                    
                    col_letter = cell_ref[0]
                    row_num_cell = int(cell_ref[1:]) if len(cell_ref) > 1 else 1
                    
                    # Get the cell value
                    # Check for shared string type
                    cell_type = cell.get('t', '')
                    cell_value_elem = cell.find(
                        '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}v'
                    )
                    cell_style = cell.get('s', '')
                    
                    val = ''
                    
                    if cell_type == 's' and cell_value_elem is not None:
                        # Shared string - get index from <v>
                        try:
                            idx = int(cell_value_elem.text)
                            val = shared_strings[idx] if idx < len(shared_strings) else ''
                        except (ValueError, IndexError):
                            val = ''
                    elif cell_value_elem is not None and cell_value_elem.text:
                        # Direct numeric value
                        val = cell_value_elem.text.strip()
                    else:
                        # Try to get text content
                        val = cell.text.strip() if cell.text else ''
                    
                    row_data_map[col_letter] = val

                self.stdout.write(f"Row {row_num}: map={list(row_data_map.keys())}")

                # Skip rows with no meaningful data
                if not any(row_data_map.values()):
                    continue

                # Map columns to model data
                # Based on analysis of shared strings:
                # Index 1: PLACE, 2: LOCATION, 3: WHAT WE DID/ORDERED
                # Index 16: RESTAURANT, 17: FOOD ORDERED, 18: RATING (1-10)
                # Index 19: OVERALL, 20: NUMBER OF VISITS
                # Index 21: COME BACK?, 22: NOTES
                
                member_name = row_data_map.get("B", "").strip()
                restaurant_name = (
                    row_data_map.get("C", "").strip()
                    or row_data_map.get("D", "").strip()
                )
                dish_name = row_data_map.get("D", "").strip() or None
                date_str = row_data_map.get("E", "").strip()
                come_back = row_data_map.get("H", "").strip()
                notes = row_data_map.get("I", "").strip()
                rating_val = row_data_map.get("D", "").strip()

                if not member_name or not restaurant_name:
                    continue

                # Get or create Member - use email as unique constraint
                # Generate a default email if not provided
                member_email = row_data_map.get("email", "").strip()
                if not member_email:
                    # Generate email from name
                    email_base = member_name.lower().replace(' ', '.')
                    member_email = f"{email_base}@test.local"
                
                try:
                    member, created_m = Member.objects.get_or_create(
                        name=member_name, email=member_email
                    )
                except Exception:
                    # Try creation with just name (email might be optional in some setups)
                    member, created_m = Member.objects.get_or_create(name=member_name)

                # Get or create Restaurant
                restaurant, created_r = Restaurant.objects.get_or_create(
                    name=restaurant_name
                )
                if created_r:
                    created += 1

                # Set come_back preference if present
                if come_back in dict(Restaurant.ComeBack.choices):
                    restaurant.come_back = come_back
                    restaurant.save(update_fields=["come_back"])
                    updated += 1

                # Set notes if present
                if notes:
                    restaurant.notes = notes
                    restaurant.save(update_fields=["notes"])

                # Parse date
                visited_on = None
                if date_str:
                    try:
                        parsed = datetime.strptime(date_str, "%B %d, %Y")
                        visited_on = parsed.date()
                    except ValueError:
                        visited_on = parse_date(date_str)

                # Get or create Dish
                dish = None
                if dish_name:
                    dish, created_d = Dish.objects.get_or_create(
                        restaurant=restaurant, name=dish_name
                    )
                    if created_d:
                        created += 1

                # Create or update Rating
                if dish and member:
                    try:
                        rating_score = Decimal("5.0")
                        if rating_val:
                            rating_score = Decimal(rating_val)
                            rating_score = max(Decimal("1"), min(Decimal("10"), rating_score))
                        
                        existing = Rating.objects.filter(
                            dish=dish, member=member
                        ).first()
                        if existing:
                            if existing.score != rating_score:
                                existing.score = rating_score
                                existing.save()
                        else:
                            Rating.objects.create(
                                dish=dish, member=member, score=rating_score
                            )
                            created += 1
                    except Exception as e:
                        pass

                # Create Visit
                if visited_on:
                    visit, created_v = Visit.objects.get_or_create(
                        restaurant=restaurant, visited_on=visited_on
                    )
                    if created_v:
                        created += 1

            self.stdout.write(
                self.style.SUCCESS(
                    f'Import complete: {created} created, {updated} updated'
                )
            )

        import_data()